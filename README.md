# kb-render

Renderer for the Kapten Beta videos: 1920x1080, 60 fps, drawn frame by frame in
Python with Pillow and piped straight into ffmpeg. Renders on GitHub Actions,
one job per slice of frames.

## Code only

This repository holds **code and nothing else**. No voice, no music, no sound
effects, no screenshots, no rendered video, no fonts that are already packaged
for Linux, no secrets. Anything that goes into a commit stays in the history
forever, even if a later commit deletes it, so media must never be committed in
the first place.

The finished master is a workflow artifact. Download it and upload it by hand;
never commit it.

## The runtime assets

The renderer needs the timing file, the voice wavs and the sound-effect kit at
run time. They live in the private repository `kapten-beta-render/kb-render-assets`
and are checked out into `_assets/` by the workflow with a read-only token stored
as the `ASSETS_TOKEN` secret. Nothing from `_assets/` is ever copied into this
repository.

## Running a render

Actions -> render-model -> Run workflow.

- `total_frames` — 249.358 s at 60 fps is 14962.
- `shards` — how many slices. The free plan runs 20 jobs at once, so 20 is the
  fastest setting; each slice is about 748 frames.
- `intro_end` — the `INTRO_END` value the film was cut with, 8.958 s. It must
  match the local build or the intro will not line up with the audio.
- `assemble` — join the slices and mux the master when every slice is done.

Each slice writes `chunk_NN.mp4` and `frames_NN.sha256` (one hash per frame).

## Checking a port against the local build

`frames_NN.sha256` exists for exactly this. Render the same frame range locally
and on a runner, then diff the two files:

    FR0=0 FR1=600 SEG_OUT=local.mp4 SEG_HASH=local.sha256 \
      python build_model.py align_full.json wav_all out.mp4
    diff local.sha256 frames_00.sha256

Frame hashes compare the pixels the renderer produced, so they are identical
across machines when the port is faithful. Do not compare mp4 files: x264 and
threading differ harmlessly between builds.
