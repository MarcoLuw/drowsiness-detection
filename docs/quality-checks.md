# Photo quality checks

MediaPipe's Face Landmarker finds the face, then the checks run in this order. The first failure asks for a new photo.

| Check | Fails when | Starting value from |
|---|---|---|
| `no_face` | No face found. If the photo is very dark or bright, that is the reason shown | |
| `multiple_faces` | 2 or more faces | |
| `too_far` | The larger side of the face is under 20% of the photo | MediaPipe model card |
| `face_cut_off` | An eye or the mouth is outside the photo, or under 70% of the face is inside | MediaPipe model card, own rule for eyes and mouth |
| `head_turned` | Turned over 30° left or right | Estimate |
| `brightness` | Mean brightness of the face outside 45–215 | Earlier study |
| `blur` | Sharpness of the face under 30 | Earlier study |
| `eyes_covered` | Eyes much darker than the cheeks, with little detail | Guess |
| `glare` | Over 20% near-white pixels around an eye | Guess |
| `mouth_covered` | Flat mouth area, with another colour than the forehead | Guess |

**Signs of drowsiness must pass:** closed eyes, a yawn and a lowered head are never a reason to reject a photo.

`quality.areas` sets how much around the eyes and mouth is measured, and the size of the skin patches they are compared with.

## Modes

| `mode` | Effect |
|---|---|
| `reject` | A failure asks for a new photo |
| `log_only` | A failure is only written to the log |
| `off` | The check does not run |

`eyes_covered`, `glare` and `mouth_covered` start as `log_only` because their values are guesses. Until they are tuned, a photo with sunglasses reaches the model.

## Tuning

1. Put clear photos in one folder and problem photos in another (about 50 each). Include closed eyes and yawns among the clear ones.
2. Measure both folders:
   ```
   uv run python -m scripts.measure_quality path/to/clear clear.csv
   uv run python -m scripts.measure_quality path/to/problem problem.csv
   ```
3. Choose limits that separate the two groups, using half of the photos. Example: clear photos have a sharpness of 60 to 400 and blurry ones 5 to 25, so 40 works.
4. Confirm on the other half. Target: at least 45 of 50 problem photos caught, and at most 2 of 50 clear ones rejected.
5. Update `settings.yaml`, and change `log_only` to `reject`.

## Known limits

- **A second person can be missed.** In a quick test, two faces were found in 22 of 30 pairs of photos placed side by side.
- **A far or very blurry face is often reported as `no_face`**, because MediaPipe does not find it.
- MediaPipe's face detector is not made for people over 2 metres away.
- In a quick test, 98 of 98 clear photos from the validation set passed. Webcam photos were not measured.
