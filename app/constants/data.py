"""Fixed lists and values."""

# Mirrors the Node server's constants/data.js urgencies and the CHECK on gold.petition_routing.urgency.
URGENCIES = ["LOW", "NORMAL", "HIGH", "URGENT"]
DEFAULT_URGENCY = "NORMAL"

# Mirrors Node constants/data.js allowedUploadTypes.
IMAGE_CONTENT_TYPES = {"jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png", "webp": "image/webp"}

# Section separator of the office document: a line containing only three dashes.
SECTION_SEPARATOR_PATTERN = r"^\s*---\s*$"

# Visitor / system message roles as stored in chat.session_log.is_system.
CHAT_HISTORY_LIMIT = 20
