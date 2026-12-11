"""Gramatica dos passos: imagem, ```bash ou bloco de codigo entre um passo e o
proximo, um ou mais de cada, em qualquer ordem. Vale para `### Step` e
`### Passo`."""

import pytest

from app.domain.ports import ValidationError
from app.domain.publication import Criticality, validate_playbook

JOB = "11111111-1111-4111-8111-111111111111"
ROTULOS = pytest.mark.parametrize("rotulo", ["Passo", "Step"])


@ROTULOS
def test_linha_em_branco_entre_passo_e_bash_e_aceita(rotulo: str) -> None:
    validado = validate_playbook(f"### {rotulo} 1: Comutar\n\n```bash\nsystem-view\n```\n")

    assert validado.command_blocks == ("system-view",)


@ROTULOS
def test_texto_imagens_e_varios_bash_no_mesmo_passo_sao_aceitos(rotulo: str) -> None:
    validado = validate_playbook(
        f"### {rotulo} 1: Preparar o pendrive\n\n"
        "Texto antes do primeiro comando.\n\n"
        "```bash\ndiskpart\n```\n\n"
        "```bash\nlist disk\n```\n\n"
        "```text\n  Disco 2    Online    57 GB\n```\n\n"
        f"### {rotulo} 2: Copiar do USB\n\n"
        f"![porta usb](assets/{JOB}/a.png)\n\n"
        f"![montagem do usb](assets/{JOB}/b.png)\n\n"
        "```bash\ncopy usb1:teste.txt harddisk:/teste.txt\n```\n\n"
        f"![listagem](assets/{JOB}/c.png)\n"
    )

    assert validado.command_blocks == (
        "diskpart",
        "list disk",
        "copy usb1:teste.txt harddisk:/teste.txt",
    )


@ROTULOS
def test_bash_depois_da_imagem_passa_pela_classificacao(rotulo: str) -> None:
    # Antes, o corpo do passo visual era pulado inteiro e este comando saia
    # publicado como criticidade baixa, fora do gate que barra o junior.
    validado = validate_playbook(
        f"### {rotulo} 1: Olhar o painel\n\n"
        f"![painel](assets/{JOB}/a.png)\n\n"
        "```bash\nrm -rf /var/lib/importante\n```\n"
    )

    assert validado.command_blocks == ("rm -rf /var/lib/importante",)
    assert validado.criticality is Criticality.HIGH


@ROTULOS
def test_passo_so_com_bloco_de_codigo_e_aceito_sem_classificar(rotulo: str) -> None:
    validado = validate_playbook(
        f"### {rotulo} 1: Conferir a configuracao\n\n"
        "```yaml\nchave: valor\n```\n\n"
        "````markdown\n### Passo 9: Exemplo\n```bash\nrm -rf /\n```\n````\n"
    )

    assert validado.command_blocks == ()
    assert validado.criticality is Criticality.LOW


@ROTULOS
def test_passo_so_com_texto_ou_codigo_inline_e_recusado(rotulo: str) -> None:
    with pytest.raises(ValidationError, match="Step 1 has no command, code block or image"):
        validate_playbook(
            f"### {rotulo} 1: Conferir\nRode `show version` e confira.\n\n"
            f"### {rotulo} 2: Executar\n```bash\necho ok\n```\n"
        )


def test_bash_sob_subtitulo_livre_entre_passos_continua_recusado() -> None:
    with pytest.raises(ValidationError, match="bash block must belong to a step"):
        validate_playbook(
            "### Passo 1: Um\n```bash\necho um\n```\n\n"
            "### Observacoes\n\nTexto.\n\n```bash\necho escondido\n```\n"
        )
