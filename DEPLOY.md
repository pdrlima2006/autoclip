# Como colocar isso no ar (site de verdade, de graça)

## Primeiro, um ponto importante

O **GitHub sozinho não roda essa ferramenta**. O GitHub Pages (a parte de "site" do GitHub) só
serve páginas estáticas — HTML, CSS, JS. Ele não executa Python, não roda o ffmpeg e não roda o
modelo de transcrição. Então só subir o código pro GitHub não vira "site ativo" — vira só um
repositório de código parado.

Pra ter um site de verdade, onde alguém cola um link ou envia um vídeo pelo navegador e recebe os
clipes prontos, você precisa de um servidor que execute o `app.py`. A opção gratuita que mais faz
sentido pra esse tipo de ferramenta é o **Hugging Face Spaces** — ele existe justamente pra hospedar
apps assim, de graça, com Python, ffmpeg e modelos de IA rodando de verdade.

## Passo a passo

### 1. Subir o código no GitHub (guarda a versão e facilita atualizar depois)
Crie uma conta no GitHub (se ainda não tiver), crie um repositório novo (pode ser privado ou
público) e suba os arquivos: `app.py`, `autoclip.py`, `requirements.txt`, `packages.txt`.

### 2. Criar uma conta no Hugging Face
Em huggingface.co, crie uma conta gratuita.

### 3. Criar um "Space" novo
No seu perfil, clique em "New Space". Escolha:
- **SDK**: Gradio
- **Hardware**: CPU basic (gratuito)
- Nome do Space, visibilidade pública ou privada

### 4. Subir os mesmos arquivos pro Space
O Space também é um repositório git. Dá pra subir pela própria interface web (arrastar os
arquivos) ou clonar o repositório do Space e fazer `git push`, do mesmo jeito que você faria no
GitHub. Coloque `app.py`, `autoclip.py`, `requirements.txt` e `packages.txt` na raiz.

### 5. Esperar o build
O Space vai instalar as dependências e os pacotes do sistema automaticamente (isso é o que o
`packages.txt` com "ffmpeg" garante). Leva alguns minutos na primeira vez.

### 6. Testar o link público
Quando o build terminar, o Space te dá uma URL pública (tipo
`https://huggingface.co/spaces/seu-usuario/nome-do-space`) — esse é o seu site ativo.

## Um aviso prático (separado da questão de direitos autorais)

Baixar vídeo do YouTube por link funciona liso no seu computador, mas, quando a ferramenta roda
num servidor na nuvem (Hugging Face, Render, Railway, qualquer um), o YouTube costuma bloquear ou
desafiar downloads vindos de IP de datacenter — é uma medida anti-bot deles, não é bug do
`yt-dlp`. Então espere que o campo "link do YouTube" falhe de vez em quando quando estiver no ar.
O campo de **upload de arquivo** não tem esse problema, porque não depende de baixar nada — por
isso ele é a opção mais confiável no site.

## Alternativa mais simples (sem Hugging Face)

Se quiser só mostrar o site rodando no seu próprio computador pra alguém (sem deploy permanente),
dá pra rodar `python app.py` localmente e usar um serviço como o `ngrok` pra gerar um link público
temporário que aponta pro seu computador. Funciona enquanto seu computador estiver ligado e
conectado — não é uma solução permanente, mas é instantânea pra testar.
