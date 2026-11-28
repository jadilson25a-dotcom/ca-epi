# ca-epi

Base dos Certificados de Aprovação (CA) de EPI do Ministério do Trabalho e Emprego,
atualizada todo dia por um robô (GitHub Actions), para o app **Controle de Materiais ·
Almoxarifado Quisisana** conferir se o CA está válido na hora da entrega.

- Fonte: sistema CAEPI do MTE (arquivo público `tgg_export_caepi`, atualizado pelo
  Ministério todo dia às 20h).
- `ca/NN.json`: CAs cujo número termina em `NN`. Cada um: `[validade, situação, equipamento]`.
- `meta.json`: quando foi atualizado e quantos CAs.

Para atualizar na hora: aba **Actions** → **Atualizar base de CAs** → **Run workflow**.

Os dados são públicos e vêm do governo; este repositório só os reorganiza.
