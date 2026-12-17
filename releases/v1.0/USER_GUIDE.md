# OralPath 1.0: user guide

*Research test version, 17 December 2026. For testing only, not for diagnosis.*

## What this app does

OralPath looks at **one photo** of an H&E-stained oral biopsy slide and suggests which of five classes it most resembles: normal mucosa, oral submucous fibrosis (OSMF), or well, moderately or poorly differentiated squamous cell carcinoma (OSCC). Everything runs on the phone. The app has no internet access and uploads nothing.

> **This is a research prototype, not a diagnostic tool.** On clean slide images it named the exact class in 37 of 79 tests. It is better at telling cancer from non-cancer: it caught 41 of 47 cancers and cleared 25 of 32 non-cancers. Grading is weak: 18 of 41. Please use it to test the workflow and to tell us where it fails.

## 1. What you need

- An Android phone with Android 10 or later and about 1.5 GB of free space.
- The file **OralPath-v1.0.apk** (377 MB).
- A microscope with H&E slides. To try the app without one, use the pictures in the **sample-images** folder.

## 2. Install the app

1. Copy **OralPath-v1.0.apk** to the phone, by USB cable or through Google Drive.
2. On the phone, open the file from the Files app.
3. Android asks whether this source may install apps. Allow it, go back, and tap **Install**.
4. If Play Protect shows a warning (the app is not from the Play Store), open **More details** and choose **Install anyway**.
5. Open OralPath. The first start prepares the model, which takes a few seconds and up to a minute on a slow phone. The app is ready when the card at the top says **Model ready**.

<table><tr><td align="center" valign="top"><img src="images/01_home.png" width="240"><br><sub>The home screen when the app is ready.</sub></td></tr></table>

If Android says the app cannot be installed, uninstall any earlier OralPath test build first. Uninstalling deletes the cases stored in the app.

## 3. Take a photo through the microscope

1. Bring the area of interest into focus by eye.
2. Tap **Take photo**. Allow camera access the first time.
3. Hold the phone camera over the eyepiece until the bright circle appears. An eyepiece phone adapter makes this much easier.
4. Move the **Zoom** slider until tissue fills the whole frame and no black ring is visible.
5. Tap the picture to focus. Use **Exposure** if the tissue looks too dark or washed out.
6. Tap the round button to take the photo.

<table><tr><td align="center" valign="top"><img src="images/03_camera.png" width="240"><br><sub>The camera screen (pointed at a blank surface here). The white frame is what will be analysed.</sub></td></tr></table>

## 4. Or choose an existing image

Tap **Choose image** and pick a picture from the phone. To try the app without a microscope, copy the pictures from the **sample-images** folder to the phone first.

## 5. Check the image

Before analysing, the app checks that the photo is something the model can be trusted on. A blue card saying **Photo quality looks OK** means you can go on. A red card lists what is wrong.

<table><tr><td align="center" valign="top"><img src="images/04_review_ok.png" width="240"><br><sub>A good photo.</sub></td> <td align="center" valign="top"><img src="images/09_review_ring.png" width="240"><br><sub>Dark eyepiece ring: zoom in.</sub></td> <td align="center" valign="top"><img src="images/10_review_colour.png" width="240"><br><sub>Yellow tint: fix the light.</sub></td></tr></table>

| The app says | What to do |
|---|---|
| This does not look like an H&E-stained slide | Wrong picture, or the colours are far off. Retake the photo. |
| Looks blurry | Refocus the microscope, tap to focus, hold still, retake. |
| Dark edges (eyepiece ring) | Zoom in until tissue fills the frame. |
| Darker than the slide images the model was trained on | Turn up the microscope light or the Exposure slider. |
| Brighter and more washed out | Turn down the light or the Exposure slider. |
| Colour cast: empty glass looks yellow, red or blue | Adjust the lamp or its filter until empty glass looks white. |
| Mostly blank or over-exposed | Move to an area with tissue. |

You can still analyse a photo that has warnings, but the result will be marked **not reliable**. In our tests these problems changed the model's answer in about half of the photos or more, so it is better to retake.

## 6. Add the case details

All fields are optional and appear on the report: patient ID, specimen or slide number, biopsy site, stain, magnification, who took the photo, and notes. The app remembers the name in **Photographed by**. Then tap **Analyse**. The answer takes about one second.

<table><tr><td align="center" valign="top"><img src="images/05_review_details.png" width="240"><br><sub>Case details before analysing.</sub></td></tr></table>

## 7. Read the result

<table><tr><td align="center" valign="top"><img src="images/06_result.png" width="240"><br><sub>A result with higher certainty.</sub></td> <td align="center" valign="top"><img src="images/07_result_more.png" width="240"><br><sub>Scroll down for all classes and the buttons.</sub></td> <td align="center" valign="top"><img src="images/08_result_low.png" width="240"><br><sub>A result with low certainty.</sub></td></tr></table>

- **Title:** the class the model finds most likely.
- **Model certainty** is one of three levels. **Higher** means the top class has 60% or more; in our test 10 of 11 such results were right. **Low** means under 60%; about 4 in 10 such results were right. **Not reliable for this photo** means the photo failed the quality check.
- **Summary:** names the second possibility whenever it has 20% or more, and gives **all cancer grades together**. Trust that combined figure more than the grade: the model separates cancer from non-cancer much better than it grades.
- **Based on 1 photo:** one field of view does not represent the whole slide.
- **All classes:** the share the model gives to each of the five classes.

<table><tr><td align="center" valign="top"><img src="images/11_review_not_slide.png" width="240"><br><sub>A photo that is not a slide is stopped here.</sub></td> <td align="center" valign="top"><img src="images/12_result_unreliable.png" width="240"><br><sub>If analysed anyway, the result card is red.</sub></td></tr></table>

## 8. Make a report

On the result screen tap **Share PDF** and choose where to send or save it. The one-page report has the photo, the case details, the AI result, and a box for the pathologist's own diagnosis and signature.

<table><tr><td align="center" valign="top"><img src="images/16_report.png" width="420"><br><sub>The PDF report.</sub></td></tr></table>

## 9. Case history

The home screen lists recent cases, and **All** opens the full list. Tap a case to open it again. **Delete case** removes the photo and result from the phone. Cases from photos that failed the quality check are marked **Photo not reliable** in red.

<table><tr><td align="center" valign="top"><img src="images/13_home_cases.png" width="240"><br><sub>Recent cases on the home screen.</sub></td> <td align="center" valign="top"><img src="images/14_history.png" width="240"><br><sub>The full list.</sub></td> <td align="center" valign="top"><img src="images/15_delete.png" width="240"><br><sub>Deleting a case.</sub></td></tr></table>

## 10. Settings

**Settings** on the home screen offers the model file and the number of processor threads. Version 1.0 contains only the fast model. Leave the threads at 4.

<table><tr><td align="center" valign="top"><img src="images/02_settings.png" width="240"><br><sub>Settings.</sub></td></tr></table>

## 11. Privacy

- The app has no internet permission. It asks only for the camera.
- Photos and case details are stored inside the app on the phone. They leave the phone only when you share a PDF.
- Uninstalling the app deletes all cases.

## 12. What we would like you to record

The most useful thing you can give us is real phone photos together with your own diagnosis.

- For each slide: your diagnosis, the app's result and certainty level, and the magnification.
- The microscope and phone you used.
- Any quality warnings, and whether retaking the photo changed the result.
- For some fields, take the photo twice and note whether the answer stayed the same.
- Anything confusing in the app or the report.

Please share the PDF reports with the **Pathologist's review** box filled in.

## 13. Known limits of version 1.0

- The exact class is right about half the time on clean slide images, and grading is weaker than that.
- The model was trained on scanned slide images, not phone photos. Changes in lighting, colour or framing often change its answer.
- It analyses one photo at a time, not a whole case.
- It gives an answer for any picture. The quality check stopped 11 of 12 non-slide pictures in our test, not all.
- It was trained on H&E slides only.

## 14. If something goes wrong

| Problem | Try this |
|---|---|
| App not installed | Free up space, uninstall an older OralPath build, and install again. Very old 32-bit phones are not supported. |
| Model failed to load, or stays on Preparing the model | Close the app and open it again. If it persists, reinstall. |
| Camera screen is black | Allow the camera in the phone's Settings, under Apps, OralPath, Permissions. |
| The answer changes between two photos of the same field | This happens in version 1.0. Please note it down for us. |
