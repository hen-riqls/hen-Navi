# IA do hen-Nave: estado atual e próximos passos

Descrição funcional completa, incluindo itens ainda não implementados:
`_IA_/txt_doc_IA.txt`.

## Objetivo

Permitir que a IA ajude a entender a página aberta, prepare texto para campos
visíveis e, após revisão e confirmação, envie um comentário individual escolhido
pela pessoa.

## Implementações atuais

- O código específico da IA está reunido no pacote `_IA_`.
- Após um pedido explícito, o navegador envia à IA o texto visível da página e os
  rótulos e tipos dos campos de texto visíveis.
- Valores digitados em campos padrão, áreas de texto e conteúdo editável não são
  incluídos no contexto construído para a IA.
- A IA pode preparar uma resposta ou um rascunho com base no conteúdo da página.
- **Preencher campo da página** lista os campos de texto disponíveis. A pessoa
  escolhe um e confirma antes de o navegador inserir a resposta.
- **Enviar comentário** só fica disponível após preencher um campo. O navegador
  procura um campo identificado como comentário/resposta e botões com rótulos
  conhecidos de envio; se houver mais de um, a pessoa escolhe qual usar.
- Antes do clique, uma confirmação final mostra a página, o campo, o botão e o
  texto completo que será enviado. O navegador confere novamente o texto e o
  botão antes de acionar uma única vez.
- O texto usado na confirmação é lido localmente pelo navegador e não é enviado
  novamente à IA. Comentários acima de 2.000 caracteres não são enviados por esse
  fluxo.
- A autorização antiga para enviar apenas o texto da página não vale como
  autorização para o novo contexto de campos; provedores na nuvem pedem uma nova
  confirmação.

## Fluxo assistido

1. A pessoa abre e navega até a publicação ou formulário que deseja tratar.
2. A pessoa pede à IA que analise a página ou prepare um texto.
3. Se quiser usar a resposta em um campo, a pessoa escolhe **Preencher campo da
   página**, seleciona o campo correto e confirma.
4. A pessoa revisa o texto já inserido e, se quiser, escolhe **Enviar comentário**.
5. A pessoa escolhe o botão de comentário e confirma o texto exato antes do clique.
6. A pessoa confere na página se o site aceitou e exibiu o comentário.

## Limites

- A IA não curte publicações.
- A IA não envia comentários em lote nem repete ações automaticamente.
- Não há rolagem automática para procurar publicações.
- Nenhum outro formulário é enviado automaticamente.
- A IA não percorre páginas repetidamente procurando publicações para interagir.
- A IA não lê os valores atuais dos campos para escolher ações.
- A interação com o site acontece somente após uma ação explícita e confirmação
  da pessoa.

O envio individual depende de rótulos acessíveis que a página expõe; se o campo
ou o botão não puder ser identificado, o texto permanece no formulário para envio
manual. O clique confirma apenas que o navegador acionou o botão, não que o site
aceitou o comentário.
