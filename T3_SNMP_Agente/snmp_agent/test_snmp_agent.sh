#!/bin/bash
###############################################################################
# test_snmp_agent.sh - Suite de testes para o agente SNMP
# Testa GET, SET, WALK e TABLE
###############################################################################

# Cores para output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Diretório do script
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

PROJECT_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"
MIB_DIR="${PROJECT_ROOT}/T2_MIB"

export MIBDIRS="+${MIB_DIR}:${SCRIPT_DIR}"
export MIBS="+AUTO-DISCOVERY-MIB"

# Configurações
COMMUNITY_RO="public"
COMMUNITY_RW="private"
HOST="localhost"
OID_BASE=".1.3.6.1.3.9999"

# Contadores
PASSED=0
FAILED=0

echo -e "${BLUE}============================================================${NC}"
echo -e "${BLUE}        TESTE DO AGENTE SNMP - AUTO-DISCOVERY-MIB${NC}"
echo -e "${BLUE}============================================================${NC}"
echo ""

# Função de teste
test_snmpget() {
    local name="$1"
    local oid="$2"
    local description="$3"
    
    echo -n "[$((PASSED + FAILED + 1))] Testando $name... "
    
    result=$(snmpget -v2c -c $COMMUNITY_RO -Oqv $HOST "$oid" 2>&1)
    exit_code=$?
    
    if [ $exit_code -eq 0 ]; then
        echo -e "${GREEN}✓ PASSOU${NC}"
        echo "    Resultado: $result"
        ((PASSED++))
    else
        echo -e "${RED}✗ FALHOU${NC}"
        echo "    Erro: $result"
        ((FAILED++))
    fi
    echo ""
}

# Função de teste SET
test_snmpset() {
    local name="$1"
    local oid="$2"
    local type="$3"
    local value="$4"
    
    echo -n "[$((PASSED + FAILED + 1))] Testando SET $name... "
    
    result=$(snmpset -v2c -c $COMMUNITY_RW $HOST "$oid" $type "$value" 2>&1)
    exit_code=$?
    
    if [ $exit_code -eq 0 ]; then
        echo -e "${GREEN}✓ PASSOU${NC}"
        echo "    Novo valor: $(echo $result | cut -d'=' -f2)"
        ((PASSED++))
    else
        echo -e "${RED}✗ FALHOU${NC}"
        echo "    Erro: $result"
        ((FAILED++))
    fi
    echo ""
}

# Função de teste WALK
test_snmpwalk() {
    local name="$1"
    local oid="$2"
    
    echo -n "[$((PASSED + FAILED + 1))] Testando WALK $name... "
    
    result=$(snmpwalk -v2c -c $COMMUNITY_RO $HOST "$oid" 2>&1)
    exit_code=$?
    count=$(echo "$result" | wc -l)
    
    if [ $exit_code -eq 0 ] && [ $count -gt 0 ]; then
        echo -e "${GREEN}✓ PASSOU${NC}"
        echo "    OIDs encontrados: $count"
        ((PASSED++))
    else
        echo -e "${RED}✗ FALHOU${NC}"
        echo "    Erro: $result"
        ((FAILED++))
    fi
    echo ""
}

# Verificar se snmpget está instalado
if ! command -v snmpget &> /dev/null; then
    echo -e "${RED}ERRO: snmpget não encontrado. Instale: sudo apt-get install snmp${NC}"
    exit 1
fi

# Verificar se agente está respondendo
echo -e "${YELLOW}Verificando conectividade...${NC}"
if ! snmpget -v2c -c $COMMUNITY_RO -t 2 -r 1 $HOST SNMPv2-MIB::sysDescr.0 &> /dev/null; then
    echo -e "${RED}ERRO: snmpd não está respondendo em $HOST${NC}"
    echo "Verifique: sudo systemctl status snmpd"
    exit 1
fi
echo -e "${GREEN}✓ snmpd respondendo${NC}"
echo ""

# ============================================================================
# TESTES GET - Variáveis Escalares
# ============================================================================

echo -e "${BLUE}--- TESTE 1: Variáveis de Controle (discoveryControlGroup) ---${NC}"
echo ""

test_snmpget "targetNetwork" \
    "${OID_BASE}.1.1.1.0" \
    "Rede alvo para descoberta"

test_snmpget "forceScanTrigger" \
    "${OID_BASE}.1.1.2.0" \
    "Trigger para scan forçado"

test_snmpget "silentMode" \
    "${OID_BASE}.1.1.3.0" \
    "Modo silencioso"

echo -e "${BLUE}--- TESTE 2: Variáveis de Status (discoveryStatusGroup) ---${NC}"
echo ""

test_snmpget "nextScanInSeconds" \
    "${OID_BASE}.1.2.1.0" \
    "Tempo restante até o próximo scan (Gauge32)"

test_snmpget "scansPerformedTotal" \
    "${OID_BASE}.1.2.2.0" \
    "Número total de scans realizados (Counter32)"

test_snmpget "lastScanDeviceCount" \
    "${OID_BASE}.1.2.3.0" \
    "Dispositivos encontrados no último scan (Gauge32)"

# ============================================================================
# TESTES SET - Variáveis Writeable
# ============================================================================

echo -e "${BLUE}--- TESTE 3: Operações SET ---${NC}"
echo ""

test_snmpset "targetNetwork" \
    "${OID_BASE}.1.1.1.0" \
    "s" \
    "10.0.0.0/24"

test_snmpset "silentMode" \
    "${OID_BASE}.1.1.3.0" \
    "i" \
    "1"

test_snmpset "forceScanTrigger" \
    "${OID_BASE}.1.1.2.0" \
    "i" \
    "1"

# Aguardar 1 segundo (trigger deve ser resetado automaticamente)
sleep 1

test_snmpget "forceScanTrigger (após reset)" \
    "${OID_BASE}.1.1.2.0" \
    "Verificar se foi resetado para 0"

# ============================================================================
# TESTES WALK
# ============================================================================

echo -e "${BLUE}--- TESTE 4: SNMP WALK ---${NC}"
echo ""

test_snmpwalk "discoveryControlGroup" \
    "${OID_BASE}.1.1"

test_snmpwalk "discoveryStatusGroup" \
    "${OID_BASE}.1.2"

test_snmpwalk "deviceTable" \
    "${OID_BASE}.1.3.1"

test_snmpwalk "Todos os OIDs da MIB" \
    "${OID_BASE}"

# ============================================================================
# TESTE TABLE
# ============================================================================

echo -e "${BLUE}--- TESTE 5: Tabela de Dispositivos ---${NC}"
echo ""

echo -n "[$((PASSED + FAILED + 1))] Testando snmptable... "
result=$(snmptable -v2c -c $COMMUNITY_RO -Ci $HOST "${OID_BASE}.1.3.1" 2>&1)
exit_code=$?

if [ $exit_code -eq 0 ]; then
    echo -e "${GREEN}✓ PASSOU${NC}"
    echo "$result" | head -20
    ((PASSED++))
else
    echo -e "${RED}✗ FALHOU${NC}"
    echo "Erro: $result"
    ((FAILED++))
fi
echo ""

# ============================================================================
# RESUMO
# ============================================================================

echo -e "${BLUE}============================================================${NC}"
echo -e "${BLUE}                    RESUMO DOS TESTES${NC}"
echo -e "${BLUE}============================================================${NC}"
echo ""
echo -e "Total de testes: $((PASSED + FAILED))"
echo -e "${GREEN}Passou: $PASSED${NC}"
echo -e "${RED}Falhou: $FAILED${NC}"
echo ""

if [ $FAILED -eq 0 ]; then
    echo -e "${GREEN}✓ TODOS OS TESTES PASSARAM!${NC}"
    exit 0
else
    echo -e "${RED}✗ ALGUNS TESTES FALHARAM${NC}"
    exit 1
fi
