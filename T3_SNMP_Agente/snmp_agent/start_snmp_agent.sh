#!/bin/bash
###############################################################################
# start_snmp_agent.sh - Script para iniciar/gerenciar agente SNMP
###############################################################################

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
AGENT_SCRIPT="$SCRIPT_DIR/snmp_agent.py"
PID_FILE="$SCRIPT_DIR/snmp_agent.pid"
LOG_FILE="$SCRIPT_DIR/snmp_agent.log"

cd "$SCRIPT_DIR"

# Cores
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

show_usage() {
    echo "Uso: $0 {start|stop|restart|status|logs|test}"
    echo ""
    echo "Comandos:"
    echo "  start   - Iniciar agente em background"
    echo "  stop    - Parar agente"
    echo "  restart - Reiniciar agente"
    echo "  status  - Verificar status do agente"
    echo "  logs    - Mostrar logs (tail -f)"
    echo "  test    - Executar suite de testes"
    exit 1
}

check_snmpd() {
    if ! systemctl is-active --quiet snmpd; then
        echo -e "${RED}ERRO: snmpd não está rodando${NC}"
        echo "Inicie com: sudo systemctl start snmpd"
        exit 1
    fi
}

start_agent() {
    echo -e "${BLUE}Iniciando agente SNMP...${NC}"
    
    # Verificar se já está rodando
    if [ -f "$PID_FILE" ]; then
        PID=$(cat "$PID_FILE")
        if ps -p $PID > /dev/null 2>&1; then
            echo -e "${YELLOW}Agente já está rodando (PID: $PID)${NC}"
            exit 0
        fi
    fi
    
    # Verificar snmpd
    check_snmpd
    
    # Verificar arquivo do agente
    if [ ! -f "$AGENT_SCRIPT" ]; then
        echo -e "${RED}ERRO: $AGENT_SCRIPT não encontrado${NC}"
        exit 1
    fi
    
    # Iniciar agente
    python3 "$AGENT_SCRIPT" > "$LOG_FILE" 2>&1 &
    PID=$!
    echo $PID > "$PID_FILE"
    
    # Aguardar inicialização
    sleep 2
    
    # Verificar se iniciou
    if ps -p $PID > /dev/null 2>&1; then
        echo -e "${GREEN}✓ Agente iniciado com sucesso (PID: $PID)${NC}"
        echo -e "${GREEN}✓ Logs em: $LOG_FILE${NC}"
        
        # Mostrar primeiras linhas do log
        echo ""
        echo "Últimas mensagens:"
        tail -15 "$LOG_FILE" | grep -E "\[OK\]|\[INFO\]|\[ERRO\]"
    else
        echo -e "${RED}✗ Falha ao iniciar agente${NC}"
        echo "Verifique o log: tail -50 $LOG_FILE"
        exit 1
    fi
}

stop_agent() {
    echo -e "${BLUE}Parando agente SNMP...${NC}"
    
    if [ ! -f "$PID_FILE" ]; then
        echo -e "${YELLOW}Agente não está rodando (PID file não existe)${NC}"
        exit 0
    fi
    
    PID=$(cat "$PID_FILE")
    
    if ps -p $PID > /dev/null 2>&1; then
        kill $PID
        sleep 1
        
        # Forçar se necessário
        if ps -p $PID > /dev/null 2>&1; then
            kill -9 $PID
            sleep 1
        fi
        
        if ! ps -p $PID > /dev/null 2>&1; then
            echo -e "${GREEN}✓ Agente parado${NC}"
            rm -f "$PID_FILE"
        else
            echo -e "${RED}✗ Falha ao parar agente${NC}"
            exit 1
        fi
    else
        echo -e "${YELLOW}Agente não está rodando${NC}"
        rm -f "$PID_FILE"
    fi
}

status_agent() {
    echo -e "${BLUE}Status do Agente SNMP:${NC}"
    echo ""
    
    # Verificar PID file
    if [ ! -f "$PID_FILE" ]; then
        echo -e "${RED}✗ Agente não está rodando (PID file não existe)${NC}"
        return 1
    fi
    
    PID=$(cat "$PID_FILE")
    
    # Verificar processo
    if ps -p $PID > /dev/null 2>&1; then
        echo -e "${GREEN}✓ Agente está RODANDO (PID: $PID)${NC}"
        echo ""
        echo "Processo:"
        ps aux | grep -E "PID|$PID" | grep -v grep
        echo ""
        echo "Memória: $(ps -o rss= -p $PID | awk '{print $1/1024 " MB"}')"
        echo "CPU: $(ps -o %cpu= -p $PID)%"
        echo ""
        echo "Log: $LOG_FILE"
        echo "Tamanho do log: $(ls -lh $LOG_FILE | awk '{print $5}')"
        
        # Testar conectividade SNMP
        echo ""
        echo "Testando conectividade SNMP..."
        if snmpget -v2c -c public -t 2 -r 1 localhost .1.3.6.1.3.9999.1.2.1.0 > /dev/null 2>&1; then
            echo -e "${GREEN}✓ Respondendo a queries SNMP${NC}"
        else
            echo -e "${RED}✗ NÃO está respondendo a queries SNMP${NC}"
        fi
        
        return 0
    else
        echo -e "${RED}✗ Agente NÃO está rodando${NC}"
        rm -f "$PID_FILE"
        return 1
    fi
}

show_logs() {
    if [ ! -f "$LOG_FILE" ]; then
        echo -e "${RED}Log file não existe: $LOG_FILE${NC}"
        exit 1
    fi
    
    echo -e "${BLUE}Logs do agente (Ctrl+C para sair):${NC}"
    echo ""
    tail -f "$LOG_FILE"
}

run_tests() {
    echo -e "${BLUE}Executando suite de testes...${NC}"
    echo ""
    
    TEST_SCRIPT="$SCRIPT_DIR/test_snmp_agent.sh"
    
    if [ ! -f "$TEST_SCRIPT" ]; then
        echo -e "${RED}Script de teste não encontrado: $TEST_SCRIPT${NC}"
        exit 1
    fi
    
    # Verificar se agente está rodando
    if [ -f "$PID_FILE" ]; then
        PID=$(cat "$PID_FILE")
        if ps -p $PID > /dev/null 2>&1; then
            echo -e "${GREEN}✓ Agente está rodando${NC}"
        else
            echo -e "${YELLOW}⚠ Agente não está rodando. Iniciando...${NC}"
            start_agent
            sleep 2
        fi
    else
        echo -e "${YELLOW}⚠ Agente não está rodando. Iniciando...${NC}"
        start_agent
        sleep 2
    fi
    
    # Executar testes
    bash "$TEST_SCRIPT"
}

# Main
case "$1" in
    start)
        start_agent
        ;;
    stop)
        stop_agent
        ;;
    restart)
        stop_agent
        sleep 1
        start_agent
        ;;
    status)
        status_agent
        ;;
    logs)
        show_logs
        ;;
    test)
        run_tests
        ;;
    *)
        show_usage
        ;;
esac
