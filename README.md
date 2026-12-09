# autoclip — corta vídeo longo em clipes verticais (grátis, sem marca d'água)

Dá um vídeo (link do YouTube ou arquivo local) e ele:
1. Baixa o vídeo (se for link) ou usa o arquivo que você mandar
2. Transcreve a fala com timestamp por palavra (roda local, de graça)
3. Escolhe os trechos com mais "gancho" (ritmo de fala, palavras de impacto, perguntas/exclamações)
4. Corta, recorta pra 9:16 e queima a legenda — pronto pra TikTok e YouTube Shorts

## Instalar (uma vez só)

Precisa de Python 3.9+ e do **ffmpeg** instalado no sistema:

- Windows: baixe em ffmpeg.org e adicione ao PATH, ou `winget install ffmpeg`
- Mac: `brew install ffmpeg`
- Linux: `sudo apt install ffmpeg`

Depois instale as bibliotecas Python:

```bash
pip install -r requirements.txt
```

Na primeira execução, o `faster-whisper` baixa um modelo de transcrição (precisa de internet nessa hora; depois disso funciona offline).

## Usar

```bash
# a partir de um link do YouTube
python autoclip.py --url "https://youtube.com/watch?v=XXXXXXXX" --num-clips 5

# a partir de um vídeo que você já tem no computador
python autoclip.py --file meu_video.mp4 --num-clips 3 --clip-length 40
```

Os clipes saem em `./clips/clip_01.mp4`, `clip_02.mp4` etc. — já verticais, já legendados, sem marca d'água nenhuma, porque o vídeo nunca passa por um site de terceiros.

Opções úteis:
- `--clip-length` — duração de cada clipe em segundos (padrão 45)
- `--num-clips` — quantos clipes gerar (padrão 5)
- `--language` — força o idioma da transcrição (ex: `pt`), ou deixa em branco pra detectar sozinho
- `--output` — pasta de saída (padrão `./clips`)

## Importante sobre direitos

Essa ferramenta é sua e não custa nada pra rodar — mas isso não muda a regra de direito autoral. Use em:
- vídeos seus;
- vídeos com licença Creative Commons;
- ou vídeos de criadores que te autorizaram a cortar e postar (por exemplo, se você virar clippador de um podcaster que te contratou pra isso).

Baixar o vídeo de outra pessoa sem autorização e postar os cortes como seu continua sendo violação de direitos autorais e dos termos de uso do YouTube e do TikTok, mesmo com uma ferramenta gratuita e própria — o problema nunca foi o preço da ferramenta, é de quem é o vídeo.
