# Measuring events in recorded video

Use a short clip the user can share. Confirm permission before bulk uploads or paid processing. Check which part of the recording it covers and agree on the unit to report. For a saved Workflow, follow [the clip preview instructions](./workflows.md#preview-images-and-videos). A visual preview helps check predictions. To produce a table, verify that the processing path also returns the events or timestamped predictions you need.

## Count vehicles crossing a line

For “how many trucks entered the yard?”, identify the vehicle classes, mark the gate line on a sample frame and confirm the entry direction. Use a detector followed by **Byte Tracker** and **Line Counter** in a Workflow. Include the line and tracked objects in a visual output for review.

Count crossings in the chosen direction. A truck visible in 40 frames that crosses once contributes one entry. Decide whether a truck leaving and entering again should count twice. A tracker ID can change after occlusion, so a crossing count alone cannot establish the number of distinct vehicles.

Compare each direction with a hand count on the same clip. Check vehicles that stop on the line, turn around or pass behind another vehicle. Report the clip interval, counts by direction and any discrepancies. Ask before connecting a live camera or deploying the Workflow.

## Measure sponsor logo exposure

For “how long was each sponsor logo visible in this baseball game?”, get the sponsor list and a sample with labeled appearances. Agree on partial logos, replays and broadcast graphics. Check that the detector identifies each brand. A generic `logo` class alone cannot attribute screen time.

1. Test on wide shots, close-ups and scenes without the target logos. Check missed small signs and false detections around cuts.
2. Use source timestamps and frame durations to form visibility intervals per brand. Preserve the source offset for a trimmed clip. Split at cuts and gaps in coverage. With sampled frames, report the sampling interval and timing uncertainty.
3. For unique screen time, merge overlapping intervals for the same brand before summing durations. For separate placements, track each sign and sum its visible intervals independently. Two signs for the same sponsor visible from 10–14 s and 12–15 s yield **5 seconds** of brand screen time or **7 placement-seconds**.
4. Return the sponsor, start, end and duration for each interval, plus totals by brand. Compare against hand-labeled intervals on the sample. Flag uncertain spans and missing coverage. These totals measure visibility only.

Use [batch processing](../roboflow-batch-processing/SKILL.md) for a requested full recording when supported. Report only the footage actually processed.
