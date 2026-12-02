---
name: Login Google no QtWebEngine
description: Distingue pop-ups web de autenticação FedCM e registra os limites do login Google em navegadores embutidos.
---

Quando o login social falha no QtWebEngine, verifique se a página pediu `window.open` ou usou FedCM. O handler `_create_popup_page` trata janelas web solicitadas pelo site, mas o FedCM é uma interface mediada pelo navegador e não cria esse tipo de janela. Erros `GSI_LOGGER` com `FedCM get() rejects` apontam para falha no fluxo de identidade, não necessariamente para o handler de pop-ups.

Não falsifique o User-Agent nem desative mecanismos de autenticação/privacidade para forçar um pop-up legado. A política OAuth do Google proíbe que um aplicativo direcione a autorização para um user-agent embutido sob seu controle; isso, por si só, não prova que todo fluxo web FedCM dentro do QtWebEngine seja proibido. Use os logs e a versão real do Chromium para identificar a causa.

**Requisito do usuário:** Quer tornar o hen-Nave seu navegador principal e usar login social em sites com Google, Facebook e outros provedores, seguindo as regras de cada provedor. O acesso ao Google não pode depender do Microsoft Edge.

**Why:** logs de uso do hen-Nave mostraram falhas FedCM no login do Pinterest mesmo com o fluxo de pop-ups implementado e coberto por testes.

**How to apply:** antes de alterar o suporte a pop-ups, classifique a API de autenticação pelo log e confira a versão Chromium do build real. Avalie cada provedor conforme suas regras; não prometa uma solução universal dentro do QtWebEngine. Não trate abrir o site no Edge como correção do login interno nem como requisito para usar o Google; obtenha aprovação antes de qualquer mudança grande no motor.
