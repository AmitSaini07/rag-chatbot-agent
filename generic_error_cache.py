import traceback
from src.utils.logger import get_logger


class ErrorHandler:
    logger = get_logger()

    ERROR_MAP = {
        "ValueError": (400, "ValueError"),
        "KeyError": (400, "KeyError"),
        "PermissionError": (403, "PermissionError"),
        "AuthenticationError":(401,"AuthenticationError"),
        "TimeoutError":(504,"TimeoutError")
    }

    @classmethod
    def handle(cls, e: Exception):

        tb_info = traceback.extract_tb(e.__traceback__)

        user_frame = next(
            (f for f in reversed(tb_info) if "/src/" in f.filename), tb_info[-1]
        )

        filename, line, func_name, code = user_frame
        # filename, line, func_name, code = tb_info[-1]

        error_name = type(e).__name__
        status, error_name = cls.ERROR_MAP.get(error_name, (500, "InternalServerError"))
        message = str(e)
        location = f"Error in file '{filename}', line {line}, in function '{func_name}' --> {code}"

        cls.logger.critical(
            f"[ERROR] {filename}:{line} in {func_name}\n"
            f"→ {code}\n"
            f"Message: {str(e)}"
            f"Traceback:\n{''.join(traceback.format_exc())}"
        )

        return {
            "type": "error",
            "error_details": {
                "status_code": status,
                "error_name": error_name,
                "message": message,
                "location": location,
            },
        }
