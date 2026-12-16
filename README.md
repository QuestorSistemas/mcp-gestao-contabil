# MCP Questor Gestão Contábil

Conecta o **Claude** ou o **OpenAI Codex** ao **Questor Gestão Contábil**: você pede em
português e a IA consulta cadastros, gera relatórios, executa rotinas e importa ou exporta dados direto
no seu sistema.

> Versão atual: **0.6.0** · Windows e Mac · Claude Desktop, Claude Code e OpenAI Codex ·
> **[Baixar a versão 0.6.0](https://github.com/QuestorSistemas/mcp-gestao-contabil/releases/latest)**

---

## O que você pode pedir

Escreva para o Claude como escreveria para um colega:

- *"Lista as empresas cadastradas"*
- *"Quais relatórios de contabilidade existem?"*
- *"Gera o balancete de saldo da empresa 1, de janeiro de 2025"*
- *"Que parâmetros o balancete precisa?"*
- *"Exporta a lista de bancos para uma planilha"*
- *"Importa o SPED Fiscal deste arquivo na empresa 1"*
- *"Qual é a versão do Questor?"*

Os relatórios, as exportações e os resultados grandes (200 registros ou mais, em CSV) são salvos
na sua pasta **Downloads**, em `gestao-contabil`.

O Claude descobre sozinho qual rotina usar e quais informações ela exige. Se faltar
alguma, ele pergunta antes de executar.

> Os exemplos falam do Claude, mas valem igual para o Codex: o MCP é o mesmo.

---

## Antes de instalar

Você vai precisar de:

| | |
|---|---|
| **Claude Desktop**, **Claude Code** ou **OpenAI Codex** | [claude.ai/download](https://claude.ai/download) · [Codex](https://developers.openai.com/codex) |
| **Node.js 18 ou mais novo** (só para Claude Code e Codex) | [nodejs.org](https://nodejs.org). O Claude Desktop já traz o que precisa. |
| **Acesso ao Questor Gestão Contábil** | O endereço do seu nHttp, um usuário e a senha. Peça ao responsável pelo Questor no seu escritório se não souber. |

O endereço costuma ser um destes:

- **Questor Cloud:** `https://gc-SEUCODIGO.questor.com.br`
- **Servidor no escritório:** `http://localhost:8080` ou o endereço do servidor na sua rede

O usuário vai no formato `usuario@conexao`, por exemplo `usuario.mcp@escritorio`.

> ⚠️ **Não use o usuário Administrador** na conexão do MCP. Por normativa de segurança,
> crie no Questor um usuário próprio para o MCP, só com as permissões de que ele precisa.

---

## Instalação

Baixe os arquivos da **[versão mais recente](https://github.com/QuestorSistemas/mcp-gestao-contabil/releases/latest)**.

**Claude Desktop (Windows e Mac)**

1. Baixe o `questor-gestao-contabil-0.6.0.mcpb` e dê dois cliques nele.
2. No Claude Desktop, confirme a instalação e informe o endereço, o usuário e a senha.

A senha fica guardada no cofre de credenciais do Windows ou do Mac.

**Claude Code ou Codex no Windows**

1. Baixe o `.mcpb` e o `instalar.cmd` na mesma pasta.
2. Dê dois cliques no `instalar.cmd` e responda o que ele perguntar: endereço, usuário e senha.

**Claude Code ou Codex no Mac ou Linux**

1. Baixe o `.mcpb` e o `instalar.sh` na mesma pasta.
2. No terminal, nessa pasta, rode `bash instalar.sh` e responda o que ele perguntar.

O instalador **testa a conexão com o Questor** antes de terminar e registra o MCP no Claude Code e no
Codex que encontrar. A senha fica cifrada no Windows e num arquivo só do seu usuário no Mac.

Para conferir, abra uma conversa nova e pergunte: *"qual a versão do Questor?"*

> Pode rodar o instalador de novo quando quiser, por exemplo para trocar a senha.
> Ele não mexe nos outros MCPs que você já tenha.

---

## Atualizações

- **Claude Desktop:** o Claude avisa quando a extensão tem versão nova.
- **Claude Code e Codex:** o MCP **avisa** numa das respostas quando sai uma versão nova. Para atualizar,
  peça: *"atualiza o MCP do Gestão Contábil"*. O Claude mostra antes o que vai mudar e só aplica depois
  que você confirmar.

Seus dados de acesso não são tocados, e a versão anterior fica guardada numa pasta de backup.
**O MCP nunca se atualiza sozinho:** ele só avisa, e quem decide é você.

**Quem usa a versão anterior (0.4, em Python)** recebe o aviso de migração para a 0.6.0. É só pedir
*"atualiza o MCP do Gestão Contábil"*: o Claude mostra a prévia e, depois da confirmação, instala a versão
nova com os mesmos dados de acesso.

---

## Antes de usar — leia os Termos de Uso

O uso do MCP segue os **[Termos de Uso de Inteligência Artificial](TERMOS_DE_USO.md)** da
Questor ([versão oficial no Questor Docs](https://docs.questor.com.br/pt-br/Produtos/termos-de-uso/termosdeusoia)).
Os pontos principais para quem usa o MCP:

- **O MCP altera o sistema de verdade.** As operações executadas por ele alteram
  diretamente o Questor e o banco de dados, podendo inclusive alterar ou excluir
  informações. **Revise cada operação antes de confirmá-la.**
- **Tenha um backup atualizado** antes de executar qualquer procedimento.
- **A responsabilidade é do usuário** pela instalação, pela desinstalação e por cada
  procedimento executado.
- **Não inclua nas consultas** dados pessoais, dados sensíveis ou informações protegidas
  por sigilo, conforme a LGPD (Lei nº 13.709/2018).
- **As respostas da IA são apoio** e não substituem a análise técnica e profissional.
  Confira e valide as informações antes de usá-las.

### Como os seus dados circulam

- **O MCP roda no seu computador** e conversa direto com o seu Questor, no servidor do
  escritório ou na Questor Cloud. Não existe nenhum serviço intermediário no meio.
- **Seu usuário e sua senha ficam só na sua máquina:** no cofre de credenciais do sistema (Claude
  Desktop) ou num arquivo só do seu usuário, cifrado no Windows (instalação por linha de comando).
- **A ferramenta de IA é sua**, contratada e operada por você. O que o Claude lê do Questor
  é enviado a ele para que possa responder, e o tratamento dessas informações segue as
  condições do fornecedor da ferramenta.
- **Nada é gravado sem a sua aprovação.** Executar rotinas e importar dados, as operações
  que alteram o Questor, exigem duas chamadas: a primeira só mostra o que seria feito, e a
  execução acontece depois que você aprovar. A trava fica no próprio MCP.
- **Quando o próprio Questor exige confirmação** numa rotina, a pergunta é mostrada a você
  antes de responder.
- **A senha não vai na URL.** O login envia usuário e senha no corpo da requisição, para que
  não fiquem gravados em logs de servidor ou de proxy.

---

## Se algo não funcionar

**O Claude não mostra as ferramentas do Questor**
Feche o Claude por completo, incluindo o ícone ao lado do relógio, e abra de novo. No Claude Desktop,
confira em Configurações › Extensões se o Questor Gestão Contábil está ativo.

**O Codex não mostra as ferramentas do Questor**
Rode `codex mcp list` num terminal. Se `gestao-contabil` não aparecer, rode o instalador de novo.

**"Node.js não encontrado" ao instalar**
Instale o Node.js 18 ou mais novo, feche a janela e rode o instalador de novo.

**O Questor parou de responder**
Peça ao Claude: *"o servidor do Questor está respondendo?"*. Ele diz se o problema está
no servidor e o que fazer. Em geral é preciso reiniciar o serviço **Questor.nHttp** no
servidor, tarefa para quem administra o Questor no escritório.

**Usuário ou senha mudaram**
No Claude Desktop, altere nas configurações da extensão. No Claude Code ou no Codex, rode o instalador
de novo e informe os novos dados.

---

## Documentação

- **[Termos de Uso](TERMOS_DE_USO.md)**, inclusive as orientações específicas para MCPs
- **[Como instalar e configurar MCPs](https://docs.questor.com.br/pt-br/Produtos/MCPs/instalacao-mcp)** e
  **[Como utilizar o MCP do Gestão Contábil](https://docs.questor.com.br/pt-br/Produtos/MCPs/utilizacao-mcp)**: guias oficiais no Questor Docs
- **[Guia de uso completo](GUIA_USO.md)**: ferramentas, exemplos, múltiplas conexões e formatos de relatório
- **[Documentação da API nHttp](docs/)**: as páginas de referência da API usada pelo MCP

<sub>A raiz deste repositório traz também a versão anterior (0.4, em Python), mantida para quem ainda não
migrou.</sub>

---

<sub>Desenvolvido pela **Questor Sistemas** — Chapecó, SC.</sub>
