# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Supervise Waitress without changing the receiver's HTTP or ROS contracts."""

import threading

POLL_INTERVAL = 0.25
WORKER_STOP_TIMEOUT = 5.0
IO_STOP_TIMEOUT = 3.0


def _open_waitress(app, host, port):
    # Waitress 3.0.2 is pinned by the server installation requirements. Its
    # socket-map API lets the I/O thread stop cooperatively, rather than
    # closing sockets from another thread while select() is using them.
    from waitress import wasyncore
    from waitress.adjustments import Adjustments
    from waitress.server import create_server
    from waitress.task import ThreadedTaskDispatcher

    sockets = {}
    dispatcher = ThreadedTaskDispatcher()

    def close():
        try:
            dispatcher.shutdown(timeout=WORKER_STOP_TIMEOUT)
            with dispatcher.lock:
                if dispatcher.threads:
                    raise RuntimeError("Waitress request workers did not stop")
        finally:
            wasyncore.close_all(sockets)

    try:
        # Supply the dispatcher so partial startup (including bind failure)
        # can clean up workers even when create_server() raises. This is a
        # Waitress 3.0.2 implementation API; retest before upgrading Waitress.
        dispatcher.set_thread_count(Adjustments().threads)
        server = create_server(
            app, host=host, port=port, map=sockets, _dispatcher=dispatcher
        )
        listeners = tuple(channel for channel in sockets.values()
                          if channel.accepting)
        if not listeners:
            raise RuntimeError("Waitress created no listening socket")
    except BaseException:
        close()
        raise

    def run(stop):
        while not stop.is_set():
            # A socket error may close a listener without raising out of
            # Waitress's event loop. Do not leave an apparently live ROS node.
            if any(not channel.accepting or channel not in sockets.values()
                   for channel in listeners):
                raise RuntimeError("Waitress listening socket closed unexpectedly")
            wasyncore.loop(
                timeout=POLL_INTERVAL, use_poll=server.adj.asyncore_use_poll,
                map=sockets, count=1,
            )

    return run, close


def run_supervised_http(app, host, port, *, spin_once, is_running):
    """Bind synchronously, supervise HTTP during ROS spin, and release resources.

    spin_once(timeout) and is_running() are injected to keep this lifecycle
    testable without ROS. A failed HTTP loop is fatal; there is no auto-restart.
    """
    run, close = _open_waitress(app, host, port)
    stop = threading.Event()
    failures = []

    def http_worker():
        try:
            run(stop)
            if not stop.is_set():
                raise RuntimeError("Waitress I/O loop returned unexpectedly")
        except BaseException as exc:
            failures.append(exc)

    thread = threading.Thread(target=http_worker, name="waitress-io", daemon=True)
    try:
        thread.start()
        while is_running():
            if not thread.is_alive():
                # http_worker records any exception or unexpected return.
                break
            spin_once(POLL_INTERVAL)
    finally:
        stop.set()
        if thread.ident is not None:
            thread.join(timeout=IO_STOP_TIMEOUT)
        if thread.is_alive():
            # Do not mutate the socket map concurrently with a stuck I/O
            # loop. Fail the process so ROS launch can shut down its peers.
            raise RuntimeError("Waitress I/O thread did not stop")
        close()
        if failures:
            raise RuntimeError("HTTP receiver failed") from failures[0]
