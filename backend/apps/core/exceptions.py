from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    """Format DRF errors into GymPilot's standard {code, message, details} envelope."""
    response = exception_handler(exc, context)
    if response is None:
        return None

    default_code = getattr(exc, "default_code", "error")
    detail = response.data
    message = str(detail.get("detail", "İşlem sırasında bir hata oluştu.")) if isinstance(detail, dict) else str(detail)

    response.data = {
        "code": str(default_code).upper(),
        "message": message,
        "details": detail,
    }
    return response
