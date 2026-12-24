"""Plain-language "why" text for every state and reason, in English and Arabic.

The dashboard shows one sentence per reason so a judge or a driver can read the
decision in two seconds. Arabic strings should be reviewed by a native speaker
on the team before the event.
"""
from __future__ import annotations

from .contracts import Reason, State

STATE_TEXT: dict[State, dict[str, str]] = {
    State.IDLE: {"en": "Idle", "ar": "في وضع الانتظار"},
    State.TRIP_ACTIVE: {"en": "Trip in progress", "ar": "الرحلة جارية"},
    State.STOP_CHECK: {"en": "Checking the bus has stopped", "ar": "التحقق من توقف الحافلة"},
    State.WAIT_FOR_STOP: {"en": "Waiting for the bus to stop", "ar": "بانتظار توقف الحافلة"},
    State.SELF_TEST: {"en": "Self-test", "ar": "فحص ذاتي"},
    State.SCANNING: {"en": "Scanning the cabin", "ar": "جارٍ فحص المقصورة"},
    State.URGENT: {"en": "URGENT: someone may still be on board", "ar": "عاجل: قد يكون هناك شخص داخل الحافلة"},
    State.RECHECK: {"en": "NOT SURE: walk the bus and look", "ar": "غير متأكد: تفقّد الحافلة بنفسك"},
    State.CLEAR_CANDIDATE: {"en": "LOOKS EMPTY: walk the bus and confirm", "ar": "تبدو خالية: تفقّد الحافلة وأكّد"},
    State.FAULT: {"en": "FAULT: the check could not be done", "ar": "عطل: لا يمكن إكمال الفحص"},
    State.HUMAN_CONFIRMED: {"en": "Human inspection confirmed", "ar": "تم تأكيد الفحص البشري"},
    State.TRIP_CLOSED: {"en": "Trip closed", "ar": "تم إغلاق الرحلة"},
}

REASON_TEXT: dict[Reason, dict[str, str]] = {
    Reason.PERSON_DETECTED: {"en": "A person was seen in the cabin.", "ar": "تم رصد شخص داخل المقصورة."},
    Reason.PERSON_UNCERTAIN: {"en": "Something that may be a person was seen; a human must look.", "ar": "رُصد ما قد يكون شخصاً؛ يجب أن يتحقق شخص بنفسه."},
    Reason.HEAT_RISING: {"en": "Cabin temperature is rising.", "ar": "درجة حرارة المقصورة في ارتفاع."},
    Reason.TEMP_HIGH: {"en": "Cabin air temperature is above the warning level.", "ar": "حرارة هواء المقصورة أعلى من حد التحذير."},
    Reason.LOW_LIGHT: {"en": "The cabin is too dark to see clearly.", "ar": "المقصورة مظلمة جداً للرؤية بوضوح."},
    Reason.LENS_BLOCKED: {"en": "The camera image is almost black; the lens may be covered.", "ar": "صورة الكاميرا شبه سوداء؛ قد تكون العدسة مغطاة."},
    Reason.CAMERA_STALE: {"en": "The camera stopped sending new images.", "ar": "توقفت الكاميرا عن إرسال صور جديدة."},
    Reason.CAMERA_FAULT: {"en": "The camera is not available.", "ar": "الكاميرا غير متاحة."},
    Reason.MODEL_FAULT: {"en": "The AI model is not available.", "ar": "نموذج الذكاء الاصطناعي غير متاح."},
    Reason.MOTION_DURING_SCAN: {"en": "The bus moved during the scan.", "ar": "تحركت الحافلة أثناء الفحص."},
    Reason.NOT_STATIONARY: {"en": "The bus did not stay still long enough.", "ar": "لم تبقَ الحافلة ثابتة مدة كافية."},
    Reason.ZONE_NOT_VISIBLE: {"en": "At least one seat is not visible from the camera.", "ar": "مقعد واحد على الأقل غير مرئي للكاميرا."},
    Reason.SENSOR_MISSING: {"en": "A required sensor is missing.", "ar": "أحد المستشعرات المطلوبة مفقود."},
    Reason.SENSOR_STALE: {"en": "A sensor reading is out of date.", "ar": "قراءة أحد المستشعرات قديمة."},
    Reason.DISTANCE_NEAR_OBJECT: {"en": "The distance sensor sees something close to its seat.", "ar": "مستشعر المسافة يرصد جسماً قريباً من المقعد."},
    Reason.ITEM_LEFT: {"en": "Something was left on a seat. Look closely: a bag can hide a child.", "ar": "يوجد غرض متروك على أحد المقاعد. تحقق جيداً، فقد تخفي الحقيبة طفلاً."},
    Reason.BRIDGE_LOST: {"en": "The link to the sensor board was lost.", "ar": "انقطع الاتصال بلوحة المستشعرات."},
    Reason.INSUFFICIENT_FRAMES: {"en": "Not enough good images were checked.", "ar": "لم يتم فحص عدد كافٍ من الصور الجيدة."},
    Reason.STORAGE_FAULT: {"en": "The event could not be saved.", "ar": "تعذّر حفظ الحدث."},
    Reason.ALL_CHECKS_PASSED: {"en": "Every visible seat looked empty in repeated checks. Walk the bus and confirm.", "ar": "بدت جميع المقاعد المرئية فارغة في فحوص متكررة. تفقّد الحافلة وأكّد."},
    Reason.ESCALATED: {"en": "No one acknowledged the alert; escalated to the school.", "ar": "لم يتم الرد على التنبيه؛ تم التصعيد إلى المدرسة."},
}


def explain(reasons, lang: str = "en") -> list[str]:
    return [REASON_TEXT[Reason(r)][lang] for r in reasons]
