# Makefile de roteamento para os trabalhos T1-T4

T1_DIR := T1_Autodescoberta
T3_AGENT_DIR := T3_SNMP_Agente/snmp_agent
AGENT_MGR := $(T3_AGENT_DIR)/start_snmp_agent.sh

.PHONY: help t1-% t3-start t3-stop t3-restart t3-status t3-logs t3-test

help:
	@echo "Trabalhos disponíveis:"
	@echo "  T1 - Autodescoberta de Rede"
	@echo "  T2 - Definição da MIB"
	@echo "  T3 - Agente SNMP"
	@echo "  T4 - Material enviado (ver pasta)"
	@echo ""
	@echo "Comandos úteis:"
	@echo "  make t1-setup     # configura ambiente do T1"
	@echo "  make t1-run       # executa software do T1"
	@echo "  make t3-start     # inicia o agente SNMP"
	@echo "  make t3-test      # executa testes do agente"
	@echo "  make help         # mostra esta mensagem"

# Encaminha qualquer alvo prefixado por t1- para o Makefile original
# Ex.: make t1-run -> make run (dentro de T1_Autodescoberta)
t1-%:
	@$(MAKE) -C $(T1_DIR) $*

# Atalhos para o gerenciamento do agente SNMP no T3
t3-start:
	@$(AGENT_MGR) start

t3-stop:
	@$(AGENT_MGR) stop

t3-restart:
	@$(AGENT_MGR) restart

t3-status:
	@$(AGENT_MGR) status

t3-logs:
	@$(AGENT_MGR) logs

t3-test:
	@$(AGENT_MGR) test
