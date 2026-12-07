#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Firas Houssein
# SPDX-License-Identifier: AGPL-3.0-only

"""Prepare a new private installation without changing existing configurations."""
import os
from pathlib import Path
import shlex
import stat
import sys
import tempfile

DEFAULT_CONFIG='''schema_version: 2
server:
  receiver:
    host: 0.0.0.0
    port: 8080
devices: {}
monitors: {}
printers: {}
'''


def check_private(path,directory=False):
    info=path.lstat()
    predicate=stat.S_ISDIR if directory else stat.S_ISREG
    if not predicate(info.st_mode) or info.st_uid!=os.getuid() or info.st_mode & 0o077:
        raise PermissionError(f'Expected a private user-owned {"directory" if directory else "file"}: {path}')


def create_file(path,text):
    temporary=None
    try:
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=path.parent,delete=False) as stream:
            temporary=Path(stream.name)
            stream.write(text);stream.flush();os.fsync(stream.fileno())
        # Atomic creation without replacing an existing file or symlink.
        os.link(temporary,path,follow_symlinks=False)
        directory=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(directory)
        finally:os.close(directory)
    finally:
        if temporary is not None:temporary.unlink(missing_ok=True)


def bootstrap(root):
    root=Path(root);root.mkdir(mode=0o700,parents=True,exist_ok=True);check_private(root,True)
    env=root/'web.env';config=root/'config.yaml'
    if env.exists() or env.is_symlink():
        check_private(env);return 'Existing web.env preserved.'
    if config.exists() or config.is_symlink():
        check_private(config)
    else:
        if any((root/name).exists() or (root/name).is_symlink() for name in ('admin.json','web_security.json','device_credentials.json','secrets.yaml','.ros-runtime')):
            raise RuntimeError('Existing installation state without web.env/config.yaml. Restore its environment manually; refusing to create replacement config.')
        create_file(config,DEFAULT_CONFIG)
    values={'FAULT_DETECTOR_CONFIG_FILE':config,'FAULT_DETECTOR_SECRETS_FILE':root/'secrets.yaml','FAULT_DETECTOR_DEVICE_CREDENTIALS_FILE':root/'device_credentials.json'}
    create_file(env,''.join(f'{key}={shlex.quote(str(value))}\n' for key,value in values.items()))
    return 'Private default environment prepared. Existing files were not overwritten.'


if __name__=='__main__':
    try:
        if os.geteuid()==0:raise PermissionError('Run as the normal desktop user, not root')
        print(bootstrap(Path.home()/'.config/fault-detector'))
    except (OSError,RuntimeError,ValueError) as exc:
        print(f'Installation configuration error: {exc}',file=sys.stderr);sys.exit(1)
