# Pinterdown 📌

`pinterdown` é uma ferramenta CLI multiplataforma em Python para baixar imagens e vídeos do Pinterest em **máxima resolução** direto pelo terminal.

[![Publish](https://github.com/HonoravelMacho/pinterdown/actions/workflows/publish.yml/badge.svg)](https://github.com/HonoravelMacho/pinterdown/actions/workflows/publish.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## 🚀 Instalação

```bash
pip install .
```

## 📖 Uso

### Uso Simples
```bash
pinterdown https://pin.it/abc123xyz
# ou com alias opcional
printerdown https://pinterest.com/pin/1234567890/
```

### Flags Opcionais
- `-o, --output DIR`: Diretório de destino (padrão: diretório atual `.`).
- `-n, --name NOME`: Sobrescreve o nome padrão extraído do Pinterest.
- `-c, --cookie COOKIE`: Passa o cookie de sessão do Pinterest para contornar barreiras anti-bot/login.
- `--only-image`: Baixa apenas se for imagem.
- `--only-video`: Baixa apenas se for vídeo.
- `--json`: Retorna saída estruturada em JSON (ideal para scripts).
- `-q, --quiet`: Modo silencioso (imprime apenas o caminho final).
- `--force`: Permite sobrescrever arquivo existente.
- `--timeout SEG`: Timeout de rede em segundos (padrão: 15).
- `--debug`: Exibe informações detalhadas de diagnóstico.
- `-v, --version`: Exibe a versão.

## 🔓 Contornando Bloqueios do Pinterest (Login Wall / Anti-Bot)
Caso o Pinterest exija autenticação para um Pin específico, você pode passar seu cookie de sessão (`_pinterest_sess`):

1. **Via Linha de Comando:**
   ```bash
   pinterdown --cookie "_pinterest_sess=seu_token_aqui" https://pin.it/...
   ```
2. **Via Variável de Ambiente (Permanente):**
   ```bash
   export PINTEREST_COOKIES="_pinterest_sess=seu_token_aqui"
   pinterdown https://pin.it/...
   ```

## 🛠️ Desenvolvimento e Testes

```bash
pip install -e .
pytest
```

## 📄 Licença
Distribuído sob a licença MIT. Veja `LICENSE` para mais detalhes.
