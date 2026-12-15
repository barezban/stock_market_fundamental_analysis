# config/constants.py

CODAL_DOCUMENT_TYPES = {
    "financial_statements": {
        "title": "اطلاعات و صورت‌های مالی",
        "description": "Financial Statements"
    },

    "monthly_reports": {
        "title": "گزارش فعالیت ماهانه",
        "description": "Monthly Activity Reports"
    },

    "agm_decisions": {
        "title": "خلاصه تصمیمات مجمع عمومی عادی سالیانه",
        "description": "Annual General Meeting Decisions"
    },

    "egm_decisions": {
        "title": "خلاصه تصمیمات مجمع عمومی فوق‌",
        "description": "Extraordinary General Meeting Decisions"
    }
}

VALID_DATE_FIELDS = {
    "date_send",
    "date_publish",
    "date_title"
}

VERSION_SUFFIXES = {
    "اصلاحیه",
    "حسابرسی نشده",
    "حسابرسی شده",
}