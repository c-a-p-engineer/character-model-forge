"""Synthesize PCM and phoneme timing using a local VOICEVOX Core install."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import wave

from voicevox_core import StyleId
from voicevox_core.blocking import Onnxruntime, OpenJtalk, Synthesizer, VoiceModelFile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("runtime", "dictionary", "model", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--text", default="こんにちは。今日は、声に合わせて口を動かすテストなのだ。")
    parser.add_argument("--suite", type=Path, help="Synthesize optional scene announcements")
    args = parser.parse_args()
    output = args.output
    output.mkdir(parents=True, exist_ok=False)
    synth = Synthesizer(onnxruntime=Onnxruntime.load_once(filename=str(args.runtime)),
                        open_jtalk=OpenJtalk(str(args.dictionary)),
                        acceleration_mode="CPU", cpu_num_threads=2)
    with VoiceModelFile.open(str(args.model)) as model:
        synth.load_voice_model(model)
    style = StyleId(3)
    query = synth.create_audio_query(args.text, style)
    audio = output / "zundamon.wav"
    audio.write_bytes(synth.synthesis(query, style))
    data = asdict(query)
    phonemes = []
    cursor = data["pre_phoneme_length"]
    for phrase in data["accent_phrases"]:
        moras = phrase["moras"] + ([phrase["pause_mora"]] if phrase["pause_mora"] else [])
        for mora in moras:
            for key in ("consonant", "vowel"):
                if mora[key] is None or not mora[f"{key}_length"]:
                    continue
                start = cursor
                cursor += mora[f"{key}_length"] / data["speed_scale"]
                phonemes.append({"phoneme": mora[key], "start": round(start, 6), "end": round(cursor, 6)})
    with wave.open(str(audio)) as wav:
        duration = wav.getnframes() / wav.getframerate()
    (output / "zundamon-timing.json").write_text(json.dumps({
        "credit": "VOICEVOX:ずんだもん", "style_id": 3,
        "voicevox_core": "0.17.1", "text": args.text,
        "duration_seconds": duration, "phonemes": phonemes,
    }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if args.suite:
        config = json.loads(args.suite.read_text(encoding="utf-8"))
        target = output / "narration"
        target.mkdir()
        for scene in config["scenes"]:
            name = scene["id"]
            if not name.isascii() or not name.replace("_", "").isalnum():
                raise ValueError(f"Invalid scene ID: {name}")
            clip = synth.create_audio_query(scene["announce"], style)
            (target / f"{name}.wav").write_bytes(synth.synthesis(clip, style))


if __name__ == "__main__":
    main()
