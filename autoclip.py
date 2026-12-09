#!/usr/bin/env python3
"""
autoclip.py — corta um vídeo longo (do YouTube ou um arquivo local) em
clipes verticais prontos para TikTok / YouTube Shorts, com legenda
embutida e sem marca d'água.

Uso:
    python autoclip.py --url "https://youtube.com/watch?v=XXXX" --num-clips 5
    python autoclip.py --file meu_video.mp4 --num-clips 3 --clip-length 40

Requisitos (instalar uma vez):
    pip install yt-dlp faster-whisper
    ffmpeg instalado e no PATH (ffmpeg.org, "sudo apt install ffmpeg"
    ou "brew install ffmpeg")

IMPORTANTE: use isso em vídeos seus, com licença Creative Commons, ou com
autorização de quem fez o vídeo. Baixar e republicar vídeo de terceiros
sem permissão é violação de direitos autorais e dos termos de uso das
plataformas — isso não muda pelo fato de a ferramenta ser sua e gratuita.
"""

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path


# --------------------------------------------------------------------------
# 1. Entrada: baixar do YouTube ou usar arquivo local
# --------------------------------------------------------------------------

def download_video(url: str, out_dir: Path) -> Path:
    out_template = str(out_dir / "source.%(ext)s")
    cmd = [
        "yt-dlp",
        "-f", "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "--merge-output-format", "mp4",
        "-o", out_template,
        url,
    ]
    subprocess.run(cmd, check=True)
    candidates = list(out_dir.glob("source.*"))
    if not candidates:
        raise RuntimeError("yt-dlp não gerou arquivo de saída.")
    return candidates[0]


def get_dimensions(video_path: Path):
    cmd = [
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height",
        "-of", "json", str(video_path),
    ]
    result = subprocess.run(cmd, check=True, capture_output=True, text=True)
    info = json.loads(result.stdout)
    stream = info["streams"][0]
    return int(stream["width"]), int(stream["height"])


def extract_audio(video_path: Path, out_dir: Path) -> Path:
    audio_path = out_dir / "audio.wav"
    cmd = [
        "ffmpeg", "-y", "-i", str(video_path),
        "-vn", "-ac", "1", "-ar", "16000",
        str(audio_path),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return audio_path


# --------------------------------------------------------------------------
# 2. Transcrição com timestamp por palavra (faster-whisper, roda local)
# --------------------------------------------------------------------------

def transcribe(audio_path: Path, language=None):
    from faster_whisper import WhisperModel

    model = WhisperModel("small", device="cpu", compute_type="int8")
    segments, _ = model.transcribe(
        str(audio_path), language=language, word_timestamps=True, vad_filter=True,
    )
    words = []
    for seg in segments:
        for w in seg.words:
            words.append({"start": w.start, "end": w.end, "text": w.word.strip()})
    return words


# --------------------------------------------------------------------------
# 3. Escolher os melhores trechos (heurística simples, sem API paga)
# --------------------------------------------------------------------------

HOOK_WORDS = [
    "nunca", "segredo", "verdade", "ninguem", "impossivel", "cuidado",
    "importante", "surpreendente", "mentira", "erro", "problema",
    "atencao", "olha", "incrivel", "chocante", "polemica",
]


def _norm(text: str) -> str:
    import unicodedata
    return "".join(
        c for c in unicodedata.normalize("NFD", text.lower())
        if unicodedata.category(c) != "Mn"
    )


def score_window(words, start, end) -> float:
    window_words = [w for w in words if start <= w["start"] < end]
    if len(window_words) < 5:
        return -1.0
    text = " ".join(_norm(w["text"]) for w in window_words)
    duration = end - start
    speech_rate = len(window_words) / duration
    hook_hits = sum(text.count(h) for h in HOOK_WORDS)
    punctuation_hits = text.count("?") + text.count("!")
    return (speech_rate * 2.0) + (hook_hits * 3.0) + (punctuation_hits * 2.0)


def select_clips(words, clip_length: float, num_clips: int, step: float = 5.0):
    if not words:
        return []
    total_duration = words[-1]["end"]
    candidates = []
    t = 0.0
    while t + clip_length <= total_duration:
        s = score_window(words, t, t + clip_length)
        if s > 0:
            candidates.append((s, t, t + clip_length))
        t += step

    candidates.sort(key=lambda c: c[0], reverse=True)
    chosen = []
    for score, start, end in candidates:
        if all(end <= cs or start >= ce for _, cs, ce in chosen):
            chosen.append((score, start, end))
        if len(chosen) >= num_clips:
            break
    chosen.sort(key=lambda c: c[1])
    return chosen


# --------------------------------------------------------------------------
# 4. Legenda (.ass) para o trecho escolhido
# --------------------------------------------------------------------------

def seconds_to_ass_time(t: float) -> str:
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = t % 60
    return f"{h:01d}:{m:02d}:{s:05.2f}"


def escape_for_filter(path_str: str) -> str:
    return path_str.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")


def build_ass(words, clip_start, clip_end, out_path: Path, group_size=4):
    header = (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        "PlayResX: 1080\n"
        "PlayResY: 1920\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, "
        "Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV\n"
        "Style: Default,Arial Black,72,&H00FFFFFF,&H00000000,1,1,4,0,2,60,60,220\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Text\n"
    )
    clip_words = [w for w in words if clip_start <= w["start"] < clip_end]
    lines = [header]
    for i in range(0, len(clip_words), group_size):
        group = clip_words[i:i + group_size]
        start = max(0.0, group[0]["start"] - clip_start)
        end = max(start + 0.1, group[-1]["end"] - clip_start)
        text = " ".join(w["text"] for w in group).upper()
        lines.append(
            f"Dialogue: 0,{seconds_to_ass_time(start)},{seconds_to_ass_time(end)},Default,{text}\n"
        )
    out_path.write_text("".join(lines), encoding="utf-8")


# --------------------------------------------------------------------------
# 5. Cortar + crop vertical + queimar legenda
# --------------------------------------------------------------------------

def make_clip(video_path: Path, start: float, end: float, ass_path: Path,
              out_path: Path, src_w: int, src_h: int):
    duration = end - start
    target_ratio = 9 / 16
    crop_w = min(src_w, int(src_h * target_ratio))
    crop_w -= crop_w % 2  # ffmpeg quer dimensões pares
    crop_x = (src_w - crop_w) // 2

    ass_escaped = escape_for_filter(str(ass_path.resolve()))
    vf = (
        f"crop={crop_w}:{src_h}:{crop_x}:0,"
        "scale=1080:1920,"
        f"subtitles='{ass_escaped}'"
    )
    cmd = [
        "ffmpeg", "-y",
        "-ss", str(start), "-t", str(duration),
        "-i", str(video_path),
        "-vf", vf,
        "-c:v", "libx264", "-preset", "fast", "-crf", "20",
        "-c:a", "aac", "-b:a", "128k",
        str(out_path),
    ]
    subprocess.run(cmd, check=True)


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Corta um vídeo longo em clipes verticais com legenda embutida."
    )
    parser.add_argument("--url", help="Link do YouTube")
    parser.add_argument("--file", help="Caminho de um vídeo local")
    parser.add_argument("--num-clips", type=int, default=5)
    parser.add_argument("--clip-length", type=float, default=45.0,
                         help="Duração de cada clipe em segundos")
    parser.add_argument("--output", default="./clips")
    parser.add_argument("--language", default=None,
                         help="Código do idioma, ex: pt, en. Deixe vazio para detectar.")
    args = parser.parse_args()

    if not args.url and not args.file:
        sys.exit("Use --url ou --file.")

    out_dir = Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)

        if args.url:
            print("Baixando vídeo...")
            video_path = download_video(args.url, tmp_dir)
        else:
            video_path = Path(args.file)

        src_w, src_h = get_dimensions(video_path)

        print("Extraindo áudio...")
        audio_path = extract_audio(video_path, tmp_dir)

        print("Transcrevendo (pode demorar alguns minutos na primeira vez)...")
        words = transcribe(audio_path, language=args.language)

        print("Selecionando os melhores trechos...")
        clips = select_clips(words, args.clip_length, args.num_clips)

        if not clips:
            sys.exit("Não encontrei trechos bons o bastante. Tente mudar --clip-length.")

        for i, (score, start, end) in enumerate(clips, 1):
            print(f"Gerando clipe {i}/{len(clips)} (score={score:.1f}, {start:.0f}s-{end:.0f}s)...")
            ass_path = tmp_dir / f"clip_{i}.ass"
            build_ass(words, start, end, ass_path)
            out_path = out_dir / f"clip_{i:02d}.mp4"
            make_clip(video_path, start, end, ass_path, out_path, src_w, src_h)

        print(f"\nPronto! {len(clips)} clipes salvos em: {out_dir.resolve()}")


if __name__ == "__main__":
    main()
