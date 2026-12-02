---
name: Comportamento de downloads
description: comportamento esperado quando um link de download abre uma aba temporária.
---

Quando um link de download abrir uma aba temporária, feche somente essa aba ao aceitar ou cancelar o diálogo de salvamento e retorne à aba que abriu o link. Enquanto a janela de salvamento estiver aberta, a página temporária em branco usa o fundo do tema, não branco; ela é necessária para o alvo de nova janela do WebEngine.

**Why:** o usuário quer um fluxo como no Google Chrome, sem abas extras sobrando nem perda da aba em que estava trabalhando. Também pediu que a página branca temporária não cause desconforto visual atrás do diálogo.

**How to apply:** associe a aba temporária à sua aba de origem, aplique o fundo do tema à página em branco e feche somente a temporária após salvar/cancelar. Ao fechá-la, selecione a origem diretamente em vez de depender da aba vizinha que o Qt escolheria.
