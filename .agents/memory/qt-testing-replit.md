---
name: Testes Qt no Replit
description: Como executar testes de interface PySide6 no ambiente headless do workspace.
---

Instalar PySide6 pelo gerenciador do workspace pode deixá-lo disponível em `.pythonlibs/bin/python`, enquanto o `python` padrão continua sem encontrá-lo. Em projetos dentro de uma subpasta, execute os testes a partir dessa pasta com o interpretador gerenciado e `QT_QPA_PLATFORM=offscreen`. As bibliotecas Qt nativas também podem faltar; Qt Widgets já exigiu `libglvnd`, `libxkbcommon`, `freetype`, `fontconfig`, `dbus`, bibliotecas X11 e `zstd`.

**Why:** Os testes pareciam indisponíveis porque o Python padrão não via o PySide6 e, depois, a importação falhava por bibliotecas nativas ausentes.

**How to apply:** Se testes Qt forem pulados após instalar PySide6, execute a importação direta para ver a exceção real, use o interpretador gerenciado e instale as bibliotecas de sistema via o gerenciador de pacotes. Ao testar um projeto aninhado, remova os arquivos de projeto temporários e restaure `.replit` depois, se a instalação tiver inicializado um projeto novo na raiz.
