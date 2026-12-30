"""Every text the gate shows for a result."""

from schema import CheckResult, RetakeReason

TIPS = "Face the camera, move close, and use good light."

RETAKE = {
    RetakeReason.NO_FACE: "No face found. Move closer and look at the camera.",
    RetakeReason.MULTIPLE_FACES: "Only one person, please.",
    RetakeReason.TOO_FAR: "Move closer.",
    RetakeReason.FACE_CUT_OFF: "Centre your face.",
    RetakeReason.HEAD_TURNED: "Face the camera.",
    RetakeReason.TOO_DARK: "Too dark. Find better light.",
    RetakeReason.TOO_BRIGHT: "Too bright. Find better light.",
    RetakeReason.BLUR: "The photo is blurry. Hold still.",
    RetakeReason.EYES_COVERED: "Your eyes are covered. Remove sunglasses.",
    RetakeReason.GLARE: "Light reflects near your eyes. Turn away from it.",
    RetakeReason.MOUTH_COVERED: "Your mouth is covered. Remove the mask.",
}

RESULT = {
    CheckResult.ALLOW: "Alert: allow",
    CheckResult.DENY: "Drowsy detection: deny",
    CheckResult.BORDERLINE: "Borderline: waiting for supervisor",
}

TECHNICAL_PROBLEM = "Technical problem, please see your supervisor."
TOO_MANY_ATTEMPTS = "Too many failed attempts."
