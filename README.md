# VISION FX Studio 22.0 — uso pessoal

Este repositório contém a configuração para compilar um instalador Windows **sem assinatura digital**.

## Para gerar o Setup.exe

1. No GitHub, em **Add file → Upload files**, envie o arquivo `VISION_FX_Studio_22_Pessoal.zip` (sem descompactar), disponível na conversa do ChatGPT.
2. Após o upload, abra a aba **Actions → Build VISION FX Windows** e selecione **Run workflow**.
3. Quando o build for concluído com sucesso, baixe o artefato **VISION-FX-Studio-22-Windows**. Dentro dele estará `VISION_FX_Studio_22_Setup.exe`.

A compilação usa GitHub Actions em Windows, instala PySide6, PyInstaller, FFmpeg e Inno Setup e executa testes de inicialização e instalação. O executável não é assinado; o Windows pode exibir um aviso de publicador desconhecido.

**Atenção:** o repositório está público. Para manter o código e os artefatos reservados ao uso pessoal, altere a visibilidade para *Private* em Settings → General → Danger Zone, se desejar.

O instalador não é considerado validado até a conclusão do workflow com sucesso.
