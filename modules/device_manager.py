# modules/device_manager.py
# Finds the microphones (input devices) available on this computer.
#
# Windows exposes every device several times (one per audio system: MME,
# DirectSound, WASAPI...). To avoid duplicates we only list devices that
# belong to the default audio system.

import pyaudio


def list_input_devices():
    """Return a list of (device_index, name) for every microphone.

    Raises an exception if the audio system cannot be read
    (the caller shows a friendly message).
    """
    audio = pyaudio.PyAudio()
    try:
        host_index = audio.get_default_host_api_info()["index"]
        devices = []
        for index in range(audio.get_device_count()):
            info = audio.get_device_info_by_index(index)
            is_same_host = info.get("hostApi") == host_index
            is_input = info.get("maxInputChannels", 0) > 0
            if is_same_host and is_input:
                devices.append((index, info["name"]))
        return devices
    finally:
        audio.terminate()  # always release PyAudio


def find_index(name):
    """Return the device index for a saved microphone name.

    Returns None (meaning "use the Windows default microphone") if the name
    is empty, the device is unplugged, or the audio system cannot be read.
    """
    if not name:
        return None
    try:
        for index, device_name in list_input_devices():
            if device_name == name:
                return index
    except Exception:
        pass
    return None