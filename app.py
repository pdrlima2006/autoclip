"""
app.py — interface web (Gradio) para o autoclip.py.
Transforma o script de linha de comando em um site de verdade,
com upload de arquivo ou campo pra colar link do YouTube.
"""

from pathlib import Path
import tempfile
import gradio as gr

import autoclip


def run_pipeline(file_path, url, num_clips, clip_length, language):
    if not file_path and not url:
        raise gr.Error("Envie um arquivo de vídeo ou cole um link do YouTube.")

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)

        if url:
            video_path = autoclip.download_video(url, tmp_dir)
        else:
            video_path = Path(file_path)

        src_w, src_h = autoclip.get_dimensions(video_path)
        audio_path = autoclip.extract_audio(video_path, tmp_dir)
        words = autoclip.transcribe(audio_path, language=language or None)
        clips = autoclip.select_clips(words, float(clip_length), int(num_clips))

        if not clips:
            raise gr.Error("Não encontrei trechos bons o bastante. Tente mudar a duração do clipe.")

        out_dir = Path(tempfile.mkdtemp())  # sobrevive além do "with", pra Gradio servir os arquivos
        outputs = []
        for i, (score, start, end) in enumerate(clips, 1):
            ass_path = tmp_dir / f"clip_{i}.ass"
            autoclip.build_ass(words, start, end, ass_path)
            out_path = out_dir / f"clip_{i:02d}.mp4"
            autoclip.make_clip(video_path, start, end, ass_path, out_path, src_w, src_h)
            outputs.append(str(out_path))

        return outputs


with gr.Blocks(title="AutoClip") as demo:
    gr.Markdown(
        "## ✂️ AutoClip — corte automático de vídeo em clipes verticais\n"
        "Envie um vídeo **ou** cole um link do YouTube. Funciona melhor enviando o arquivo direto "
        "(links do YouTube podem falhar quando rodando num servidor na nuvem — veja o DEPLOY.md)."
    )
    with gr.Row():
        file_in = gr.Video(label="Vídeo (arquivo)")
        url_in = gr.Textbox(label="ou link do YouTube", placeholder="https://youtube.com/watch?v=...")
    with gr.Row():
        num_clips = gr.Slider(1, 10, value=5, step=1, label="Quantidade de clipes")
        clip_length = gr.Slider(15, 90, value=45, step=5, label="Duração de cada clipe (s)")
        language = gr.Textbox(label="Idioma (ex: pt)", placeholder="deixe vazio pra detectar sozinho")
    btn = gr.Button("Gerar clipes", variant="primary")
    output_files = gr.Files(label="Clipes gerados")
    btn.click(
        run_pipeline,
        inputs=[file_in, url_in, num_clips, clip_length, language],
        outputs=output_files,
    )

if __name__ == "__main__":
    demo.launch()
