# Organização dos Trabalhos de Gerenciamento de Redes

Este repositório está dividido por entregas (`T1` a `T4`) para que o professor possa
acessar cada trabalho de forma direta. Utilize a tabela abaixo como guia rápido:

| Pasta | Conteúdo | Observações |
|-------|----------|-------------|
| `T1_Autodescoberta/` | Software completo de autodescoberta de rede | Contém fontes Python, bases SQLite e o `Makefile` original para executar o projeto. |
| `T2_MIB/` | Definição da MIB `AUTO-DISCOVERY-MIB` | Inclui o arquivo oficial da MIB e material de apoio. |
| `T3_SNMP_Agente/` | Agente SNMP que expõe a MIB | Scripts e utilitários para iniciar, testar e monitorar o agente. |
| `T4_Arthur_Leitao/` | Material enviado por Arthur Leitão | Referência ao material recebido por e-mail. |

## Como executar rapidamente

- **Trabalho 1**: `make -C T1_Autodescoberta run` (ver `T1_Autodescoberta/README.md` para detalhes).
- **Trabalho 3**: `make snmp-start` (help completo: `make help`).

> Dica: o `Makefile` na raiz encaminha automaticamente os comandos para as pastas
correspondentes.

Caso precise conferir apenas um trabalho específico, basta abrir diretamente a pasta
indicada acima.
