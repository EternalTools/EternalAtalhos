<p align="center">
  <img src="icone.png" alt="EternalAtalhos" width="128">
</p>

# EternalAtalhos

> Aperte uma combinação de teclas (por exemplo **Ctrl + Alt + A**) e um programa abre — de qualquer lugar, mesmo com
> outro programa na frente.

**⬇️ O jeito mais fácil:** baixe o **[EternalTools-Instalador.exe](https://github.com/EternalTools/EternalTools/releases/latest/download/EternalTools-Instalador.exe)**, abra e clique em **Instalar** no EternalAtalhos. Ele cuida das atualizações, e não precisa de Python. Se o Windows avisar, clique em **Mais informações ▸ Executar assim mesmo**. [Conheça o EternalTools](https://github.com/EternalTools/EternalTools).

<!-- imagens -->
<p align="center">
  <img src="docs/demo.gif" alt="O EternalAtalhos cria uma combinação de teclas para um programa" width="760">
</p>

<p align="center">
  <a href="docs/atalhos.png"><img src="docs/atalhos.png" alt="Os atalhos" title="Os atalhos" width="760"></a>
</p>
<!-- /imagens -->

Da família **EternalTools**.

**Idioma:** português ou inglês, na aba **Opções**. A escolha vale para todas as ferramentas EternalTools (o EternalDub e o EternalSite têm a opção deles).

## Como abrir

- **Pelo EternalTools (o mais fácil):** baixe o [instalador](https://github.com/EternalTools/EternalTools/releases/latest/download/EternalTools-Instalador.exe) e clique em **Instalar** no canal
  **EternalAtalhos**.
- **Pelo código:** dois cliques em `Iniciar_EternalAtalhos.bat`. Na primeira vez ele instala o **PySide6** se faltar
  (sem mexer na versão que já está instalada).
- **Como programa:** dois cliques em `Gerar_EXE.bat`; depois use `dist\EternalAtalhos\EternalAtalhos.exe`.

Ele fica **perto do relógio** (bandeja do Windows). Os atalhos só funcionam enquanto ele está ligado. Na aba **Opções**
dá para marcar **Abrir junto com o Windows**.

## Criar uma associação

1. Clique em **Nova**.
2. Clique no campo **Teclas** e aperte a combinação. Precisa ter **Ctrl**, **Alt** ou **Win** (F13–F24 e as teclas de
   mídia podem ir sozinhas). **Backspace** apaga.
3. Em **Programa**, clique em **…** e escolha o `.exe` ou um atalho `.lnk` (também dá para arrastar da Área de Trabalho
   para a janela). Serve também uma pasta ou um endereço de site.
4. **Argumentos** é opcional (por exemplo um arquivo para o programa já abrir).
5. **OK** ou **Aplicar**. Na coluna **Situação** aparece **Ligado**.

**Testar** (ou dois cliques na linha) abre o programa na hora, sem precisar das teclas.

## Teclas que já existem (atalhos do Windows)

O Windows deixa gravar uma **tecla de atalho** dentro de um atalho `.lnk` (Propriedades ▸ Tecla de atalho). Se o
atalho estiver na **Área de Trabalho** ou no **Menu Iniciar**, a tecla funciona sozinha, sem nenhum programa ligado —
é assim que o **Ctrl + Alt + E** abre o EternalTools. Essas teclas não aparecem em lugar nenhum do Windows; o
EternalAtalhos procura todas e mostra na lista como **Do Windows**:

- para **trocar**, selecione a linha, aperte a combinação nova no campo **Teclas** e **Aplicar**;
- para **apagar**, selecione a linha e clique em **Remover tecla** (só a tecla sai; o atalho continua lá) e **Aplicar**.

Às vezes o Windows só percebe a mudança quando o Explorer reinicia; o app confere e, se precisar, oferece reiniciar
(a barra de tarefas some por alguns segundos). Atalhos do Menu Iniciar de todos os usuários só mudam abrindo o
EternalAtalhos como administrador.

Teclas registradas por programas que estão abertos não aparecem na lista (o Windows não diz quem são); elas só se
mostram como **Em uso por outro programa** quando você tenta usar a mesma combinação.

## Situações

| Situação | O que fazer |
|---|---|
| Ligado | Pronto. |
| Do Windows | Tecla gravada num atalho `.lnk`; funciona mesmo com o EternalAtalhos desligado. |
| Ligado (tira o “/”) | No teclado brasileiro, Ctrl + Alt é o **AltGr**: Ctrl + Alt + Q digita “/”. Com o atalho ligado você não consegue digitar esse caractere — melhor trocar a combinação. |
| Em uso por outro programa | Outro programa (ou o próprio Windows) já usa essa combinação. Escolha outra. |
| Falta aplicar | Clique em **Aplicar** ou **OK**. |
| Repetido | Duas associações com as mesmas teclas. |
| Programa não encontrado | O arquivo mudou de lugar. Escolha de novo. |

## Onde ficam as associações

`%APPDATA%\EternalAtalhos\atalhos.json` (botão **Abrir a pasta** na aba Opções). Erros inesperados vão para
`erros.log` na mesma pasta.

## Como funciona

Os atalhos são registrados no próprio Windows (`RegisterHotKey`): o EternalAtalhos não lê o que você digita, só é
avisado quando uma das combinações registradas é apertada. O programa é aberto como num duplo clique (`os.startfile`).
