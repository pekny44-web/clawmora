# 9. 12.: synthetic VO with phoneme times (pip install espeakng-loader) for scripts/mouth_eval.py
# tts.py "text" out.wav out_events.json  (espeak-ng via ctypes; phoneme events with audio positions)
import ctypes as C, sys, json, wave, struct, espeakng_loader as E
lib = C.CDLL(E.get_library_path())
class U(C.Union): _fields_ = [("number", C.c_int), ("name", C.c_char_p), ("string", C.c_char * 8)]
class EV(C.Structure): _fields_ = [("type", C.c_int), ("uid", C.c_uint), ("text_position", C.c_int), ("length", C.c_int),
                                   ("audio_position", C.c_int), ("sample", C.c_int), ("user_data", C.c_void_p), ("id", U)]
CB = C.CFUNCTYPE(C.c_int, C.POINTER(C.c_short), C.c_int, C.POINTER(EV))
pcm, evs = [], []
def cb(wav, n, ev):
    if n > 0: pcm.extend(wav[:n])
    i = 0
    while ev[i].type != 0:
        e = ev[i]
        if e.type == 7: evs.append(("ph", e.audio_position, e.id.string.decode('latin1')))
        elif e.type == 1: evs.append(("w", e.audio_position, e.text_position))
        i += 1
    return 0
cbf = CB(cb)
sr = lib.espeak_Initialize(1, 0, E.get_data_path().encode(), 1)
lib.espeak_SetSynthCallback(cbf); lib.espeak_SetVoiceByName(b"en-us")
lib.espeak_SetParameter(1, int(sys.argv[4]) if len(sys.argv) > 4 else 150, 0)  # rate wpm
t = sys.argv[1].encode(); lib.espeak_Synth(t, len(t) + 1, 0, 1, 0, 1, None, None); lib.espeak_Synchronize()
w = wave.open(sys.argv[2], "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(struct.pack(f"<{len(pcm)}h", *pcm)); w.close()
json.dump({"sr": sr, "events": evs}, open(sys.argv[3], "w")); print(sr, len(pcm) / sr, len(evs))
