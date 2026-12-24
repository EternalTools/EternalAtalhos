# SPDX-License-Identifier: MIT
# -*- coding: utf-8 -*-
"""EternalAtalhos_en.py - interface em inglês: {texto em português: texto em inglês}.

A chave é o modelo exato passado a _t() no código, com os mesmos campos (%s, %d, {nome}...). Para melhorar uma
tradução, mude só o segundo texto. tests/test_idioma.py (ou rodar este arquivo) confere campos e sobras.
"""

EN = {
    "Espaço":
        "Space",
    "Voltar (navegador)":
        "Back (browser)",
    "Avançar (navegador)":
        "Forward (browser)",
    "Atualizar (navegador)":
        "Refresh (browser)",
    "Parar (navegador)":
        "Stop (browser)",
    "Pesquisar":
        "Search",
    "Favoritos":
        "Favorites",
    "Página inicial":
        "Home page",
    "Mudo":
        "Mute",
    "Próxima faixa":
        "Next track",
    "Faixa anterior":
        "Previous track",
    "Parar mídia":
        "Stop media",
    "Mídia":
        "Media",
    "Aplicativo 1":
        "Application 1",
    "Aplicativo 2":
        "Application 2",
    "Tecla {vk:#04x}":
        "Key {vk:#04x}",
    "Faltam as teclas":
        "Keys missing",
    "Use Ctrl, Alt ou Win junto":
        "Use Ctrl, Alt or Win with it",
    "O arquivo de atalhos estava estragado e foi guardado como {name}.\n({e})":
        "The shortcuts file was damaged and was kept as {name}.\n({e})",
    "(nenhum)":
        "(none)",
    "Atalho do Windows não aceita Win":
        "Windows shortcut does not accept Win",
    "Falta o programa":
        "Program missing",
    "Repetido":
        "Repeated",
    "Nenhum programa escolhido para este atalho.":
        "No program chosen for this shortcut.",
    "Não achei o programa:\n{prog}":
        "Program not found:\n{prog}",
    "Não parece um atalho do Windows:\n{caminho}":
        "Does not look like a Windows shortcut:\n{caminho}",
    "Só funciona no Windows":
        "Only works on Windows",
    "Em uso por outro programa":
        "In use by another program",
    "Erro do Windows {erro}":
        "Windows error {erro}",
    "aperte as teclas":
        "press the keys",
    "Atalhos":
        "Shortcuts",
    "Opções":
        "Options",
    "Cancelar":
        "Cancel",
    "Aplicar":
        "Apply",
    "Associações":
        "Associations",
    "Teclas":
        "Keys",
    "Abre":
        "Opens",
    "Situação":
        "Status",
    "Nova":
        "New",
    "Remover":
        "Remove",
    "Testar":
        "Test",
    "Clique em Nova, depois no campo Teclas, e aperte a combinação (por exemplo Ctrl + Alt + A). Escolha o "
    "programa. Backspace apaga as teclas. Também dá para arrastar um programa para cá.\n\n“Do Windows” = tecla "
    "gravada num atalho da Área de Trabalho ou do Menu Iniciar. Dá para trocar ou remover.\n\nAs mudanças "
    "valem depois de OK ou Aplicar. Fechando a janela, o EternalAtalhos continua ligado perto do relógio.":
        "Click New, then the Keys field, and press the combination (for example Ctrl + Alt + A). Choose the "
        "program. Backspace clears the keys. You can also drag a program here.\n\n“From Windows” = key stored in a "
        "Desktop or Start Menu shortcut. It can be changed or removed.\n\nChanges take effect after OK or Apply. "
        "When you close the window, EternalAtalhos stays on near the clock.",
    "&Teclas:":
        "&Keys:",
    "programa, pasta ou site":
        "program, folder or website",
    "Procurar o programa":
        "Find the program",
    "&Programa:":
        "&Program:",
    "(opcional)":
        "(optional)",
    "&Argumentos:":
        "&Arguments:",
    "ⓘ Do Windows":
        "ⓘ From Windows",
    "Atalho do Windows: a tecla fica gravada no próprio atalho (.lnk) e funciona mesmo com o EternalAtalhos "
    "desligado. Remover só apaga a tecla, não o atalho.":
        "Windows shortcut: the key is stored in the shortcut itself (.lnk) and works even with EternalAtalhos "
        "off. Remove only deletes the key, not the shortcut.",
    "Início":
        "Start",
    "Ao ligar o computador":
        "When the computer starts",
    "Abrir com o Windows":
        "Open with Windows",
    "Abrir o EternalAtalhos junto com o Windows\n(escondido, perto do relógio)":
        "Open EternalAtalhos together with Windows\n(hidden, near the clock)",
    "Arquivo":
        "File",
    "Onde ficam as associações":
        "Where the associations are stored",
    "Pasta":
        "Folder",
    "Abrir a pasta":
        "Open the folder",
    "Desligar":
        "Turn off",
    "Desligar e sair":
        "Turn off and quit",
    "Desligar os atalhos e sair":
        "Turn off the shortcuts and quit",
    "Os atalhos só funcionam com o EternalAtalhos ligado.":
        "Shortcuts only work while EternalAtalhos is on.",
    "Abrir o EternalAtalhos":
        "Open EternalAtalhos",
    "Pausar os atalhos":
        "Pause shortcuts",
    "Sair":
        "Exit",
    "Falta aplicar":
        "Not applied yet",
    "Do Windows (sem “{car}”)":
        "From Windows (no “{car}”)",
    "Do Windows":
        "From Windows",
    "Pausado":
        "Paused",
    "Programa não encontrado":
        "Program not found",
    "Ligado (sem “{car}”)":
        "On (no “{car}”)",
    "Ligado":
        "On",
    "(sem teclas)":
        "(no keys)",
    "{NOME} — pausado":
        "{NOME} — paused",
    "{NOME} — {ligados} atalho(s) ligado(s)":
        "{NOME} — {ligados} shortcut(s) on",
    "Remover tecla":
        "Remove key",
    " (por exemplo Ctrl + Alt + A).":
        " (for example Ctrl + Alt + A).",
    "Atenção: no seu teclado {texto_atalho} é o AltGr, que digita “{car}”. Com este atalho ligado você não "
    "vai conseguir digitar “{car}”.":
        "Note: on your keyboard {texto_atalho} is AltGr, which types “{car}”. With this shortcut on you will not "
        "be able to type “{car}”.",
    "⚠ Bloqueia “{car}”":
        "⚠ Blocks “{car}”",
    "Escolha o programa":
        "Choose the program",
    "Programas e atalhos (*.exe *.lnk *.bat *.cmd *.url);;Todos os arquivos (*.*)":
        "Programs and shortcuts (*.exe *.lnk *.bat *.cmd *.url);;All files (*.*)",
    "Não consegui abrir.\n\n{e}":
        "Could not open it.\n\n{e}",
    "Arrume estas associações antes:\n\n":
        "Fix these associations first:\n\n",
    "Não consegui salvar as associações.\n\n{e}":
        "Could not save the associations.\n\n{e}",
    "Não consegui mudar estes atalhos do Windows:\n\n":
        "Could not change these Windows shortcuts:\n\n",
    "• {nome}: o Windows não deixou (atalho de todos os usuários). Abra o EternalAtalhos como administrador "
    "ou mude pelas Propriedades do atalho.\n  {lnk}":
        "• {nome}: Windows did not allow it (shortcut for all users). Open EternalAtalhos as administrator or "
        "change it in the shortcut's Properties.\n  {lnk}",
    "• {texto_atalho} ainda abre “{nome}”":
        "• {texto_atalho} still opens “{nome}”",
    "• {texto_atalho} ainda não abre “{nome}”":
        "• {texto_atalho} does not open “{nome}” yet",
    "O Windows ainda não pegou a mudança:\n\n":
        "Windows has not picked up the change yet:\n\n",
    "\n\nSaia da conta e entre de novo (ou reinicie o computador).":
        "\n\nSign out and back in (or restart the computer).",
    "O Windows só relê as teclas dos atalhos quando o Explorer (Área de Trabalho e barra de tarefas) "
    "reinicia:\n\n":
        "Windows only rereads shortcut keys when Explorer (Desktop and taskbar) restarts:\n\n",
    "\n\nReiniciar o Explorer agora? A barra de tarefas some por alguns segundos e as janelas de pastas "
    "abertas fecham.":
        "\n\nRestart Explorer now? The taskbar disappears for a few seconds and open folder windows close.",
    "Aplicar as mudanças antes de fechar?":
        "Apply the changes before closing?",
    "Continuo ligado aqui perto do relógio. Os atalhos continuam funcionando.":
        "I'm still on here near the clock. The shortcuts keep working.",
    "{NOME}: não consegui abrir":
        "{NOME}: could not open",
    "Não consegui mudar esta opção.\n\n{e}":
        "Could not change this option.\n\n{e}",
    "Deu um erro inesperado:\n\n{valor}\n\n(detalhes em erros.log)":
        "An unexpected error occurred:\n\n{valor}\n\n(details in erros.log)",
    "Não consegui guardar o idioma: %s":
        "Could not save the language: %s",
}
