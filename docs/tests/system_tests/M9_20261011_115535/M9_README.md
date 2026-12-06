# M9 --- ESP32-CAM Client Posting Frequency and End-to-End System Test

## Objective

The final experiment of M9 was used to determine a practical
image-posting frequency for the ESP32-CAM client.

The experiment evaluated the complete data path:

``` text
ESP32-CAM
    ↓
Wi-Fi / HTTP POST
    ↓
HTTP receiver
    ↓
ROS 2 topics
    ↓
Vision detector
    ↓
Filament detector
    ↓
Fault manager
```

The main question was:

> **How frequently should the ESP32-CAM capture and post an image to the
> server during normal printer operation?**

The frequency had to provide sufficiently frequent observations of the
print while avoiding unnecessary network traffic and processing.

------------------------------------------------------------------------

## Test Setup

The experiment used the ESP32-CAM sensor client connected to the ROS 2
server.

The client was configured to:

-   capture one image;
-   send it to the server using HTTP POST;
-   wait for the configured interval;
-   repeat the process.

The nominal posting interval was **3 seconds**.

The server recorded the received data in ROS 2, and the experiment was
recorded using `rosbag2` with MCAP storage.

Network traffic was additionally recorded using `tcpdump`.

------------------------------------------------------------------------

## Test Procedure

The system was allowed to run continuously while the printer and
filament monitoring pipeline were operating.

During the experiment:

1.  The ESP32-CAM captured and posted images continuously.
2.  Image, filament telemetry, filament results, and vision results were
    recorded in ROS 2.
3.  Fault events were recorded by the fault manager.
4.  Network traffic between the ESP32-CAM and the HTTP receiver was
    captured with `tcpdump`.
5.  At the end of the printing part of the experiment, the print was
    finished.
6.  After the print was over, a spaghetti object was intentionally
    placed in front of the camera to verify the vision detector response
    to a visible spaghetti condition.
7.  The ESP32 was intentionally restarted as part of the final test
    procedure. Therefore, the resulting interruption and frame-ID reset
    are **not considered a system failure**.

------------------------------------------------------------------------

## Recorded Data

The ROS bag contained:

  Item                                            Result
  ----------------------------- ------------------------
  ROS bag duration                3367.44 s (\~56.1 min)
  Total ROS messages                                4653
  Images                                             970
  Filament telemetry messages                        970
  Filament result messages                           970
  Vision result messages                             970
  Fault events                                       758
  Bag size                                      35.9 MiB
  Storage                                           MCAP
  ROS distribution                                 Jazzy

The four main per-frame topics each contained **970 messages**, showing
that every recorded image had corresponding filament telemetry, filament
result, and vision result messages.

------------------------------------------------------------------------

## Public Distribution and Data Anonymization

The original experimental recordings are retained to support
transparency and reproducibility.

Before public distribution, private deployment identifiers were
replaced with anonymized equivalents in the diagnostic recordings
and network logs. These include network addresses, MAC addresses,
Wi-Fi network names, hostnames, interface names, and personal
filesystem paths.

The anonymization preserves timestamps, packet sizes, sequence
numbers, HTTP status codes, sensor measurements, and recorded
performance data.

The original MCAP recording remains unchanged.

This recording uses historical M9 ROS 2 message definitions.
Some interfaces differ from the current production implementation;
direct replay into the current system is therefore not guaranteed
to be compatible.

## Posting Frequency

The measured frame intervals were analyzed using the ESP32 capture
uptime.

The results were:

  Metric               Inter-frame interval
  ------------------ ----------------------
  Nominal interval                **3.0 s**
  Median                        **\~3.0 s**
  P95                          **\~3.12 s**

The large interruption associated with the intentional ESP32 restart was
excluded when evaluating the normal posting cadence.

The client therefore maintained a stable approximately **3-second
posting interval** during normal operation.

------------------------------------------------------------------------

## Network Results

The HTTP traffic was analyzed using the captured TCP traffic.

The capture contained **794 HTTP POST requests**, all of which received
an HTTP `200 OK` response.

For the normal HTTP transactions:

  Metric                        Result
  ------------------------- ----------
  Median POST transaction     \~107 ms
  P95                         \~266 ms
  P99                         \~506 ms
  Maximum                     \~4.62 s

No TCP retransmission, duplicate-ACK, or out-of-order annotations were
observed in the analyzed capture.

The results indicate that the network transfer time is substantially
shorter than the 3-second posting interval under the tested conditions.

------------------------------------------------------------------------

## ROS 2 Processing

### Vision

The time between the corresponding image message and vision result was
approximately:

  Metric         Result
  --------- -----------
  Mean          \~41 ms
  Median      \~43.5 ms
  P95         \~51.8 ms
  P99         \~52.9 ms
  Maximum     \~55.1 ms

Therefore, vision processing was not the limiting factor for a 3-second
client posting interval.

### Filament Processing

Filament processing was considerably faster:

  Metric         Result
  --------- -----------
  Median      \~0.46 ms
  P95         \~0.62 ms
  Maximum     \~1.54 ms

The processing time of the filament detector is negligible compared with
the image acquisition, transmission, and posting interval.

------------------------------------------------------------------------

## Fault Detection Observations

### Tangle

The filament telemetry contained:

-   591 frames with normal filament state;
-   379 frames with tangle state.

Several separate tangle periods were observed during the experiment,
including a long continuous period.

This demonstrates that the filament sensor was able to remain in the
tangle state for multiple consecutive client cycles and return to the
normal state afterward.

### Runout

All 970 recorded telemetry messages reported:

``` text
runout_state = present
```

No runout event occurred during this experiment.

Therefore, this experiment demonstrates stable operation without false
runout detection, but it does not provide a sensitivity measurement for
an actual runout event.

### Stuck Detection

The filament detector reported stuck-filament conditions during the
experiment.

The filament detector identified periods in which the filament was not moving. 
The final FaultEvent additionally considers printer operating state, so a stuck-filament condition while the printer is not printing does not by itself produce a stuck_detected fault.

------------------------------------------------------------------------

## Spaghetti Detection at the End of the Experiment

After the printing part of the experiment was completed, spaghetti was
intentionally placed in front of the camera.

The vision detector responded with substantially higher
spaghetti-confidence values during the corresponding frames.

The strongest sequence included:

    Frame   Spaghetti confidence
  ------- ----------------------
      787                  0.528
      788                  0.748
      789                  0.731
      790                  0.790
      791                  0.831

The maximum recorded spaghetti confidence was therefore **0.831**.

This confirms that the vision pipeline was able to respond to the
deliberately introduced spaghetti condition at the end of the test.

------------------------------------------------------------------------

## ESP32 Restart

The ESP32 was intentionally restarted at the end of the experiment.

This caused:

-   the frame counter to restart;
-   the ESP32 uptime to reset;
-   an interruption in the continuous frame stream.

The recorded sequence contains the transition from approximately:

``` text
frame 43
uptime ≈ 142.7 s
```

to:

``` text
frame 1
uptime ≈ 16.7 s
```

This behavior was caused by the intentional restart and is therefore
**not treated as an ESP32 reliability failure in this experiment**.

------------------------------------------------------------------------

## Decision

Based on the measurements, the selected client posting frequency for the
current MVP is:

# **1 frame every 3 seconds**

This corresponds to approximately:

``` text
0.33 frames/second
```

or:

``` text
20 frames/minute
```

### Why 3 seconds?

The experiments show that:

-   the ESP32 can maintain the cadence reliably during normal operation;
-   the HTTP transfer normally completes far faster than the 3-second
    interval;
-   the ROS 2 pipeline receives the recorded frames consistently;
-   vision processing takes only approximately 40--45 ms per frame;
-   filament processing requires less than 1 ms in typical cases;
-   a 3-second interval provides substantially more frequent
    observations than slower intervals without creating a significant
    processing burden.

For the current fault-detection MVP, the system does not require
video-rate monitoring. The objective is to detect persistent print
failures rather than reconstruct every instantaneous movement of the
printer.

A 3-second interval therefore provides a practical balance between:

-   fault-detection responsiveness;
-   network traffic;
-   ESP32 workload;
-   server processing;
-   image storage;
-   overall system stability.

------------------------------------------------------------------------

## M9 Conclusion

M9 established the baseline camera and client configuration for the
current MVP.

The experiments resulted in the following decisions:

  -----------------------------------------------------------------------
  Parameter                           Selected configuration
  ----------------------------------- -----------------------------------
  Camera FOV                          **120°**

  Image resolution                    **1024 × 768 (XGA)**

  JPEG quality                        **12**

  ArUco motion detection              **Dropped from MVP**

  Motion detection fallback           **Whole-image pixel difference /
                                      printer API approach**

  Client posting interval             **3 seconds**
  -----------------------------------------------------------------------

The final end-to-end test demonstrated that the selected configuration
can continuously capture, transmit, process, and classify images through
the ROS 2 pipeline at the selected 3-second cadence.

The remaining issues identified during the experiment concern
fault-state integration rather than the client posting frequency itself
and can be addressed in subsequent milestones.

**M9 is therefore considered complete.**
