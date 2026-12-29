"""Testes do validador: python3 -m unittest discover -s scripts"""
import tempfile
import unittest
from pathlib import Path

from validar import validar_catalogo


class Catalogo(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.raiz = Path(tmp.name)
        self.skill("base")

    def skill(self, nome, corpo="", toml=None, **campos):
        pasta = self.raiz / "skills" / nome
        pasta.mkdir(parents=True, exist_ok=True)
        campos = {"name": nome, "description": "Faz algo.", **campos}
        linhas = "\n".join(f"{k}: {v}" for k, v in campos.items())
        (pasta / "SKILL.md").write_bytes(f"---\n{linhas}\n---\n{corpo}".encode())
        if toml is not None:
            (pasta / "skill.toml").write_text(toml, encoding="utf-8")
        return pasta

    def erro(self, trecho):
        erros, _ = validar_catalogo(self.raiz)
        self.assertTrue(any(trecho in e for e in erros), erros)

    def test_valido(self):
        self.skill("outra", "[base](../base/SKILL.md)", 'schema = 1\ndependencias = ["base"]')
        self.assertEqual(validar_catalogo(self.raiz), ([], 2))

    def test_catalogo_vazio(self):
        self.assertTrue(validar_catalogo(self.raiz / "nada")[0])

    def test_nome_diferente(self):
        self.skill("base", name="errado")
        self.erro("difere")

    def test_description_longa(self):
        self.skill("base", description="x" * 1025)
        self.erro("description")

    def test_skill_md_ausente(self):
        (self.raiz / "skills" / "vazia").mkdir()
        self.erro("SKILL.md ausente")

    def test_link_quebrado(self):
        self.skill("base", "[x](nada.md)")
        self.erro("link quebrado")

    def test_link_para_skill_nao_declarada(self):
        self.skill("outra", "[base](../base/SKILL.md)")
        self.erro("fora da skill")

    def test_link_simbolico(self):
        (self.skill("base") / "x").symlink_to("/etc/hostname")
        self.erro("link simbólico")

    def test_crlf(self):
        (self.skill("base") / "x.sh").write_bytes(b"a\r\n")
        self.erro("LF")

    def test_ps1_com_acento(self):
        (self.skill("base") / "x.ps1").write_text("# ação", encoding="utf-8")
        self.erro("BOM")

    def test_dependencia_inexistente(self):
        self.skill("base", toml='schema = 1\ndependencias = ["nada"]')
        self.erro("dependência inexistente")

    def test_dependencia_circular(self):
        self.skill("base", toml='schema = 1\ndependencias = ["outra"]')
        self.skill("outra", toml='schema = 1\ndependencias = ["base"]')
        self.erro("circular")

    def test_manifesto_invalido(self):
        casos = {
            "schema = 2": "schema",
            "schema = 1\nextra = 1": "desconhecida",
            'schema = 1\nsistemas = ["mac"]': "sistemas",
            'schema = 1\n[[programas]]\nnome = "x"\ninstalar.linux = "y"': "sem comandos",
            'schema = 1\n[[programas]]\nnome = "x"\ncomandos = ["x"]': "instalar",
            "schema =": "skill.toml",
        }
        for toml, trecho in casos.items():
            with self.subTest(toml=toml):
                self.skill("base", toml=toml)
                self.erro(trecho)


if __name__ == "__main__":
    unittest.main()
