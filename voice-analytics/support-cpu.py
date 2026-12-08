import ctranslate2

print("CTranslate2 version:", ctranslate2.__version__)

print(
    "Supported compute types:",
    ctranslate2.get_supported_compute_types("cpu")
)