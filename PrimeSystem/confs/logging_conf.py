LOGGING = {
    "version": 1,
    "disable_existing_loggers": True,
    "formatters": {
        "verbose": {
            "format": "{levelname} {asctime} {module} {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",  # Optional: Adds a format for better readability
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
    "loggers": {
        "django": {  # Captures Django's internal logs (e.g., server errors)
            "handlers": ["console"],
            "level": "ERROR",
            "propagate": False,  # Prevent propagation to other loggers
        },
        "django.request": {  # Specifically for HTTP request-related errors (e.g., 500 errors)
            "handlers": ["console"],
            "level": "ERROR",
            "propagate": False,
        },
        "django.server": {  # For errors from the development server
            "handlers": ["console"],
            "level": "ERROR",
            "propagate": False,
        },
    },
}