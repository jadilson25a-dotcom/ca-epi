#!/usr/bin/env python3
"""Baixa a base de CAs de EPI do Ministério do Trabalho (sistema CAEPI) e gera
arquivos pequenos para o app do almoxarifado consultar.

Saída:
  ca/00.json ... ca/99.json  -> {"46269": ["2029-03-15", "VÁLIDO", "CALÇADO OCUPACIONAL"], ...}
                                (o arquivo é escolhido pelos 2 últimos dígitos do CA)
  meta.json                  -> quando foi atualizado, de onde veio e quantos CAs
"""
import ftplib, io, json, os, re, sys, time, urllib.request, zipfile
from datetime import datetime, timezone

FTP_HOST = "ftp.mtps.gov.br"
FTP_DIR = "portal/fiscalizacao/seguranca-e-saude-no-trabalho/caepi/"
URLS = [
    "https://www.gov.br/trabalho-e-emprego/pt-br/assuntos/inspecao-do-trabalho/seguranca-e-saude-no-trabalho/equipamentos-de-protecao-individual-epi/tgg_export_caepi.zip/@@download/file",
    "https://www.gov.br/trabalho-e-emprego/pt-br/assuntos/inspecao-do-trabalho/seguranca-e-saude-no-trabalho/equipamentos-de-protecao-individual-epi/tgg_export_caepi.zip",
]
MINIMO = 10000  # menos que isso = arquivo estranho; não sobrescreve a base boa


def baixar_ftp():
    ftp = ftplib.FTP(FTP_HOST, timeout=120)
    ftp.login()
    ftp.cwd(FTP_DIR)
    buf = io.BytesIO()
    ftp.retrbinary("RETR tgg_export_caepi.zip", buf.write)
    ftp.quit()
    return buf.getvalue()


def baixar_https(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (almoxarifado-quisisana ca-epi)"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return r.read()


def baixar():
    erros = []
    fontes = [("ftp", baixar_ftp)] + [("https", (lambda u=u: baixar_https(u))) for u in URLS]
    for nome, f in fontes:
        for tentativa in range(3):
            try:
                dados = f()
                if dados[:2] == b"PK":
                    return dados, nome
                erros.append(f"{nome}: não veio um .zip ({len(dados)} bytes)")
                break
            except Exception as e:  # noqa: BLE001
                erros.append(f"{nome} (tentativa {tentativa + 1}): {e}")
                time.sleep(10)
    raise SystemExit("Não consegui baixar a base do CAEPI:\n" + "\n".join(erros))


def texto_do_zip(dados):
    z = zipfile.ZipFile(io.BytesIO(dados))
    nome = next((n for n in z.namelist() if n.lower().endswith(".txt")), z.namelist()[0])
    bruto = z.read(nome)
    for cod in ("utf-8", "latin-1"):
        try:
            return bruto.decode(cod)
        except UnicodeDecodeError:
            pass
    return bruto.decode("latin-1", "replace")


def data_iso(s):
    s = (s or "").strip().split(" ")[0]
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%Y/%m/%d"):
        try:
            return datetime.strptime(s, fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass
    return ""


def ler(texto):
    cas = {}
    for linha in texto.splitlines():
        if not linha.strip():
            continue
        c = linha.split("|")
        if len(c) > 19:  # nome de empresa com "|" dentro
            c = re.split(r"(?<! )\|", linha)
        if len(c) < 8:
            continue
        num = re.sub(r"\D", "", c[0]).lstrip("0")
        if not num:  # cabeçalho ou linha ruim
            continue
        val = data_iso(c[1])
        sit = c[2].strip().upper()
        nome = re.sub(r"\s+", " ", c[7]).strip().upper()[:70]
        velho = cas.get(num)
        if velho is None or val > velho[0]:
            cas[num] = [val, sit, nome]
    return cas


def gravar(cas, fonte):
    os.makedirs("ca", exist_ok=True)
    grupos = {f"{i:02d}": {} for i in range(100)}
    for num, v in cas.items():
        grupos[f"{int(num) % 100:02d}"][num] = v
    for k, g in grupos.items():
        with open(f"ca/{k}.json", "w", encoding="utf-8") as f:
            json.dump(dict(sorted(g.items(), key=lambda x: int(x[0]))), f, ensure_ascii=False, separators=(",", ":"))
    meta = {
        "atualizado": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        "fonte": fonte,
        "total": len(cas),
        "origem": "Ministério do Trabalho e Emprego · sistema CAEPI (tgg_export_caepi)",
    }
    with open("meta.json", "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=1)
    return meta


def main():
    if len(sys.argv) > 1:  # teste local: python atualizar.py arquivo.zip
        dados, fonte = open(sys.argv[1], "rb").read(), "arquivo local"
    else:
        dados, fonte = baixar()
    cas = ler(texto_do_zip(dados))
    if len(cas) < MINIMO:
        raise SystemExit(f"Só {len(cas)} CAs no arquivo. Algo mudou no formato; a base antiga foi mantida.")
    print(gravar(cas, fonte))


if __name__ == "__main__":
    main()
