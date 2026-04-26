# Photo Organizer

Aplicativo local para organização inteligente de fotos de família. Desenvolvido em Python com interface gráfica (CustomTkinter).

## Funcionalidades
- **Seleção de Pastas:** Escolha facilmente o diretório de entrada (fotos a checar) e o repositório central.
- **Verificação de Duplicatas:** 
  - **Hash Exato (SHA-256):** Garante a detecção de arquivos idênticos, mesmo que renomeados.
  - **Similaridade (Perceptual Hash):** Detecta imagens iguais mesmo que tenham sido redimensionadas ou sofrido leve compressão.
- **Organização Segura:** As fotos duplicadas são ignoradas e as novas são **copiadas** (sem risco de perda) para uma subpasta `unsorted` dentro do seu repositório.
- **Tratamento de Colisão:** Renomeia automaticamente imagens com o mesmo nome para evitar substituições.

## Instalação

Certifique-se de ter o Python instalado (recomendado 3.11 ou superior).
No terminal, instale as dependências:

```bash
pip install -r requirements.txt
```

## Como Executar

No terminal, execute o arquivo principal:

```bash
python photo_organizer.py
```
