# Image Occlusion Enhanced — EasyOCR Edition
### Documentação Completa

---

## 📋 Índice

1. [O que é este programa?](#o-que-é-este-programa)
2. [Comparação: Original vs. EasyOCR Edition](#comparação-original-vs-easyocr-edition)
3. [Pré-requisitos e Instalação](#pré-requisitos-e-instalação)
4. [Como Usar](#como-usar)
5. [Geração de Etiquetas com IA](#geração-de-etiquetas-com-ia)
6. [Funcionamento Técnico](#funcionamento-técnico)
7. [Arquivos Modificados e Novos](#arquivos-modificados-e-novos)
8. [Solução de Problemas](#solução-de-problemas)

---

## O que é este programa?

**Image Occlusion Enhanced — EasyOCR Edition** é uma modificação do complemento oficial de Anki [Image Occlusion Enhanced](https://ankiweb.net/shared/info/1374772155), criado por Aristotelis P. (glutanimate).

A modificação adiciona dois recursos principais ao editor de oclusões:

1. **Detecção automática de caixas** via **EasyOCR** — ao clicar em "Auto Detect", a IA localiza todos os textos da imagem e desenha as máscaras amarelas sobre eles automaticamente.
2. **Geração inteligente de etiquetas** via **IA generativa** (OpenAI ou Maritaca AI) — ao marcar o checkbox "with tags", a IA analisa a imagem e gera uma lista de etiquetas semânticas e precisas para organizar seus flashcards.

> **Caso de uso principal:** Criação rápida de flashcards de oclusão de imagem para estudo de anatomia, histologia, fisiologia ou qualquer outra área que envolva imagens com rótulos de texto.

---

## Comparação: Original vs. EasyOCR Edition

| Característica | **Image Occlusion Enhanced (Original)** | **Image Occlusion Enhanced — EasyOCR Edition** |
|---|---|---|
| **Detecção de caixas de oclusão** | ❌ Manual | ✅ Automática com EasyOCR |
| **Criação de tags** | ❌ Manual | ✅ Automática via IA (OpenAI ou Maritaca AI) |
| **Velocidade de criação** | 🐢 Lenta | ⚡ Rápida |
| **Dependências extras** | Nenhuma | Python + EasyOCR + chave de API |
| **Interface** | Original | Original + botão "Auto Detect" + checkbox "with tags" |
| **Ferramentas de edição manual** | ✅ Completo | ✅ Completo (herda tudo do original) |
| **Compatibilidade com baralhos existentes** | — | ✅ Total |
| **Modelos de IA para tags** | — | OpenAI `gpt-4o-mini` / Maritaca AI `sabiazinho-4` |

### Quando usar cada recurso?

| Situação | Recomendação |
|---|---|
| Imagem com muitos rótulos de texto | Use **Auto Detect** + **with tags** |
| Imagem com poucos rótulos, prefer manual | Use apenas **with tags** para gerar as etiquetas |
| Nenhum acesso à internet / sem chave de API | Use apenas **Auto Detect** sem o checkbox |
| Quer controle total | Desmarcado tudo — mode 100% manual original |

---

## Pré-requisitos e Instalação

### 1. Requisitos do Sistema

- **Anki**: versão 2.1.50 ou superior (testado na 25.09.2)
- **Python 3.8+** instalado no Windows (o Python normal do sistema, não o embutido do Anki)
- **EasyOCR** instalado no Python do sistema (necessário para o botão "Auto Detect")
- **Chave de API** da OpenAI ou Maritaca AI (necessário apenas para o checkbox "with tags")

### 2. Instalar o EasyOCR

Abra o **Prompt de Comando** e execute:

```cmd
pip install easyocr
```

Para verificar:
```cmd
python -c "import easyocr; print('OK')"
```

### 3. Obter uma Chave de API

Escolha um dos provedores suportados:

| Provedor | Modelo Usado | Onde obter a chave |
|---|---|---|
| **OpenAI** | `gpt-4o-mini` | [platform.openai.com](https://platform.openai.com) |
| **Maritaca AI (BR)** | `sabiazinho-4` | [plataforma.maritaca.ai](https://plataforma.maritaca.ai) |

### 4. Instalar o Complemento no Anki

1. Abra a pasta de complementos: no Anki, vá em **Ferramentas → Complementos → Abrir pasta de complementos**.
2. Apague qualquer pasta `image_occlusion_enhanced` existente.
3. Copie a pasta `image_occlusion_enhanced` de dentro de `image-occlusion-enhanced-main_EasyOCR\src\` e cole na pasta `addons21`.
4. Reinicie o Anki.

---

## Como Usar

### Botão "Auto Detect (EasyOCR)"

Detecta automaticamente os textos da imagem e desenha as caixas amarelas de oclusão.

1. Abra o editor de Image Occlusion e carregue uma imagem.
2. Clique no botão **"Auto Detect (EasyOCR)"**.
3. O botão mudará para **"Detecting..."** enquanto processa.
4. As caixas amarelas aparecerão sobre cada texto detectado.
5. Ajuste manualmente se necessário e clique em "Hide All, Guess One" para criar os cards.

> **Nota:** Na primeira execução, o EasyOCR baixa os modelos de IA (~400 MB). Pode levar 1-2 minutos. Nas próximas vezes é muito mais rápido.

### Checkbox "with tags"

Gera etiquetas inteligentes usando IA, independentemente de usar o Auto Detect ou não.

1. Marque a caixinha **"with tags"**.
2. Uma janela de configuração abrirá automaticamente.
3. Selecione o provedor, confirme/edite o URL e cole sua chave de API.
4. Clique em **OK** — a IA começa a gerar as tags **imediatamente** em segundo plano.
5. Enquanto aguarda, a caixinha fica desabilitada. Quando terminar, as tags aparecem no campo de Etiquetas.
6. Você pode então desenhar as oclusões manualmente ou usar o "Auto Detect".

> **Dica:** O checkbox "with tags" e o botão "Auto Detect" são **totalmente independentes**. Você pode usar um sem o outro.

---

## Geração de Etiquetas com IA

### Janela de Configuração de API

A janela aparece **sempre que você marca o checkbox** "with tags". Ela vem pré-preenchida com os dados salvos anteriormente, para que você possa:

- Confirmar rapidamente clicando em **OK** (sem precisar redigitar nada).
- Trocar o provedor, URL ou chave quando necessário.

Se você cancelar, o checkbox é desmarcado automaticamente.

### Onde as Configurações São Salvas

As configurações (URL da API e chave) são salvas no **perfil do Anki**, usando o sistema nativo do aplicativo:

```python
mw.pm.profile["imgocc_llm_api"] = {
    "api_base_url": "https://chat.maritaca.ai/api",
    "api_key": "sua_chave"
}
```

Isso significa:
- ✅ Sem arquivos extras no sistema.
- ✅ A chave é preservada mesmo após atualizações do complemento.
- ⚠️ A configuração é **por perfil do Anki** — se você criar um perfil novo, precisará configurar novamente.

### Processamento em Paralelo

Quando você usa **"Auto Detect" com "with tags" ativado**, as duas tarefas disparam ao mesmo tempo:

- **Thread 1:** EasyOCR processa a imagem e gera as coordenadas das caixas.
- **Thread 2:** A API de IA analisa a imagem e retorna as tags.

O resultado final é aplicado quando ambas terminam. Isso significa que você não perde tempo extra esperando!

---

## Funcionamento Técnico

### Arquitetura Isolada (Por que isso importa?)

O Anki roda dentro de um ambiente Python **fechado** sem acesso a bibliotecas externas como PyTorch. Para contornar isso, o complemento usa uma **arquitetura de subprocesso**:

```
Anki (Python interno isolado)
│
└── editor.py
    ├── [Botão Auto Detect]
    │   └── mw.taskman.run_in_background()
    │       └── ThreadPoolExecutor (2 threads)
    │           ├── Thread 1: auto_occlusion.py
    │           │   └── [Processo externo: py easyocr_worker.py <imagem>]
    │           │       └── Retorna EASYOCR_RESULT:[{left, top, width, height}, ...]
    │           │
    │           └── Thread 2: llm_tags.py (somente se "with tags" marcado)
    │               └── requests.post(API_URL, imagem_base64)
    │                   └── Retorna lista de tags
    │
    └── on_done callback
        ├── svgCanvas.addSvgElementFromJson(...) → desenha retângulos
        └── tags_edit.setText(...) → aplica etiquetas
    │
    └── [Checkbox "with tags"]
        └── mw.taskman.run_in_background()
            └── llm_tags.py → tags aplicadas imediatamente
```

### Modelos de IA

| Provedor | URL Base | Modelo |
|---|---|---|
| OpenAI | `https://api.openai.com/v1` | `gpt-4o-mini` |
| Maritaca AI | `https://chat.maritaca.ai/api` | `sabiazinho-4` |
| Custom | Qualquer URL compatível com OpenAI | Definido pelo URL |

---

## Arquivos Modificados e Novos

| Arquivo | Status | Descrição |
|---|---|---|
| `editor.py` | **MODIFICADO** | Botão "Auto Detect", checkbox "with tags", `ApiConfigDialog`, métodos `runAutoDetect`, `_on_tags_checkbox_toggled`, `_generate_tags_from_llm` |
| `auto_occlusion.py` | **NOVO** | Ponte que chama `easyocr_worker.py` como subprocesso e retorna as coordenadas |
| `easyocr_worker.py` | **NOVO** | Script externo independente que executa o EasyOCR fora do Anki |
| `llm_tags.py` | **NOVO** | Módulo que envia a imagem (em base64) para a API de IA e retorna as tags limpas |
| Todos os outros arquivos | **INTOCADOS** | Funcionalidade original 100% preservada |

---

## Solução de Problemas

### "No text regions detected"
A imagem pode ter texto com baixa resolução, muito pequeno ou em diagonal. O EasyOCR tem melhor desempenho com texto impresso horizontal e legível.

### Botão trava em "Detecting..."
Na primeira execução, o EasyOCR baixa os modelos (~400 MB). Aguarde 1-2 minutos. Nas próximas execuções, será de 5-15 segundos.

### Erro de DNS / "getaddrinfo failed" com Maritaca AI
Isso indica que a URL da Maritaca salva no seu perfil está desatualizada. O programa detecta e corrige isso automaticamente ao marcar o checkbox "with tags". Se persistir, clique em "with tags", selecione "Maritaca AI" no menu da janela e clique em OK para sobrescrever a configuração.

### "ModuleNotFoundError: No module named 'easyocr'"
Execute `pip install easyocr` no Prompt de Comando e reinicie o Anki.

### As tags não aparecem após clicar OK
Verifique se a imagem já estava carregada no editor quando você marcou o checkbox. A geração de tags requer que `image_path` esteja disponível.

### Erro ao carregar o complemento
Verifique se você copiou **apenas** a pasta `image_occlusion_enhanced` (e não a pasta `src` inteira) para o `addons21`. Confirme também que não há outra versão ativa do "Image Occlusion Enhanced" (ID `1374772155`) instalada ao mesmo tempo.
