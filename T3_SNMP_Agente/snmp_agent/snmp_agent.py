#!/usr/bin/env python3
"""
Agente SNMP para AUTO-DISCOVERY-MIB
Implementa protocolo AgentX usando biblioteca netsnmpagent
Lê dados de status.json e disponibiliza via SNMP

Autor: André Renner
Data: 2025-12-01
Versão: 1.0
"""

import sys
import os
import signal
import time
import json
import ipaddress
import datetime
import threading
import netsnmpagent

# ============================================================================
# CONFIGURAÇÕES GLOBAIS
# ============================================================================

AGENT_NAME = "AutoDiscoveryAgent"
MASTER_SOCKET = "tcp:localhost:705"
# Diretórios base ajustados para o novo layout do trabalho
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(BASE_DIR, "..", ".."))
MIB_DIR = os.path.join(PROJECT_ROOT, "T2_MIB")

STATUS_FILE = os.path.join(BASE_DIR, "status.json")
UPDATE_INTERVAL = 5  # segundos entre atualizações

# OID base da MIB (experimental.9999)
OID_BASE = ".1.3.6.1.3.9999"


def parse_timestamp(timestamp_str):
    """Converter string de data/hora para datetime."""
    if not timestamp_str:
        return None
    patterns = (
        "%Y-%m-%d %H:%M:%S",
        "%Y-%m-%dT%H:%M:%S",
    )
    for pattern in patterns:
        try:
            return datetime.datetime.strptime(timestamp_str, pattern)
        except ValueError:
            continue
    return None

# Diretório de persistência para arquivos do Net-SNMP
PERSIST_DIR = os.path.join(BASE_DIR, ".snmp_persist")
os.makedirs(PERSIST_DIR, exist_ok=True)
os.environ.setdefault("NETSNMP_PERSISTENT_DIR", PERSIST_DIR)
os.environ.setdefault("NETSNMP_TEMP_FILE_PATTERN", os.path.join(PERSIST_DIR, "snmp-agentXXXXXX"))

# ============================================================================
# CLASSE PRINCIPAL DO AGENTE
# ============================================================================

class AutoDiscoveryAgent:
    """
    Agente SNMP que implementa AUTO-DISCOVERY-MIB via AgentX
    """
    
    def __init__(self):
        """Inicializar agente SNMP"""
        self.running = True
        self.agent = None
        self.snmp_vars = {}
        self.start_datetime = datetime.datetime.now()
        
        # Encontrar arquivo MIB
        mib_path = os.path.join(MIB_DIR, "AUTO-DISCOVERY-MIB.txt")
        
        if not os.path.exists(mib_path):
            print(f"[ERRO] MIB não encontrada: {mib_path}")
            sys.exit(1)
        
        try:
            # Criar agente netsnmp
            self.agent = netsnmpagent.netsnmpAgent(
                AgentName=AGENT_NAME,
                MasterSocket=MASTER_SOCKET,
                MIBFiles=[mib_path],
                PersistenceDir=PERSIST_DIR
            )
            print(f"[OK] Agente SNMP criado: {AGENT_NAME}")
            print(f"[OK] MIB carregada: {mib_path}")
        except Exception as e:
            print(f"[ERRO] Falha ao criar agente: {e}")
            print(f"[INFO] Verifique se snmpd está rodando com AgentX")
            sys.exit(1)


    def register_oids(self):
        """Registrar todos os OIDs da AUTO-DISCOVERY-MIB"""
        print("[INFO] Registrando OIDs da MIB...")
        
        try:
            # ================================================================
            # GRUPO: discoveryControlGroup (.1.1)
            # ================================================================
            
            self.snmp_vars['targetNetwork'] = self.agent.DisplayString(
                initval="192.168.1.0/24",
                oidstr=f"{OID_BASE}.1.1.1",
                writable=True
            )
            
            self.snmp_vars['forceScanTrigger'] = self.agent.Integer32(
                initval=0,
                oidstr=f"{OID_BASE}.1.1.2",
                writable=True
            )
            
            self.snmp_vars['silentMode'] = self.agent.Integer32(
                initval=0,
                oidstr=f"{OID_BASE}.1.1.3",
                writable=True
            )
            
            # ================================================================
            # GRUPO: discoveryStatusGroup (.1.2)
            # ================================================================

            self.snmp_vars['nextScanInSeconds'] = self.agent.Unsigned32(
                initval=0,
                oidstr=f"{OID_BASE}.1.2.1",
                writable=False
            )

            self.snmp_vars['scansPerformedTotal'] = self.agent.Counter32(
                initval=0,
                oidstr=f"{OID_BASE}.1.2.2",
                writable=False
            )

            self.snmp_vars['lastScanDeviceCount'] = self.agent.Unsigned32(
                initval=0,
                oidstr=f"{OID_BASE}.1.2.3",
                writable=False
            )
            
            # ================================================================
            # TABELA: deviceTable (.1.3.1)
            # ================================================================
            
            self.snmp_vars['deviceTable'] = self.agent.Table(
                oidstr=f"{OID_BASE}.1.3.1",
                indexes=[
                    self.agent.Integer32()  # deviceIndex (coluna 1)
                ],
                columns=[
                    (2, self.agent.IpAddress("0.0.0.0")),   # deviceIpAddress
                    (3, self.agent.DisplayString("")),      # deviceMacAddress
                    (4, self.agent.Integer32(1)),            # deviceStatus
                    (5, self.agent.DisplayString("")),      # deviceManufacturer
                    (6, self.agent.DisplayString("")),      # deviceRole
                    (7, self.agent.TimeTicks(0)),            # deviceFirstSeen
                    (8, self.agent.Integer32(0)),            # deviceTTL
                    (9, self.agent.DisplayString("")),      # deviceSNMPName
                    (10, self.agent.DisplayString("")),     # deviceOpenPorts
                ]
            )
            
            print(f"[OK] {len(self.snmp_vars)} OIDs registrados com sucesso")
            scalar_total = len(self.snmp_vars) - 1  # remove deviceTable
            print(f"[OK] {scalar_total} variáveis escalares")
            print(f"[OK] 1 tabela com 9 colunas")
            
        except Exception as e:
            print(f"[ERRO] Falha ao registrar OIDs: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)


    def load_status_file(self):
        """Carregar dados do arquivo status.json"""
        try:
            if not os.path.exists(STATUS_FILE):
                return None
            
            with open(STATUS_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            return data
            
        except json.JSONDecodeError as e:
            print(f"[AVISO] Erro ao decodificar {STATUS_FILE}: {e}")
            return None
        except Exception as e:
            print(f"[AVISO] Erro ao ler {STATUS_FILE}: {e}")
            return None
    
    def update_snmp_data(self):
        """Atualizar variáveis SNMP a partir do status.json"""
        data = self.load_status_file()
        
        if data is None:
            return
        
        try:
            # Atualizar variáveis escalares alinhadas à MIB
            target_network = data.get('targetNetwork')
            if target_network is not None:
                self.snmp_vars['targetNetwork'].update(str(target_network).encode('utf-8'))

            silent_mode = data.get('silentMode')
            if silent_mode is not None:
                silent_value = self._coerce_silent_mode(silent_mode)
                if silent_value is not None:
                    self.snmp_vars['silentMode'].update(silent_value)

            next_scan = self._to_non_negative_int(data.get('nextScanInSeconds', 0))
            self.snmp_vars['nextScanInSeconds'].update(next_scan)

            scans_total_raw = data.get('scansPerformedTotal')
            if scans_total_raw is None:
                scans_total_raw = data.get('totalScans')
            if scans_total_raw is None and isinstance(data.get('scanHistory'), list):
                scans_total_raw = len(data['scanHistory'])
            scans_total = self._to_non_negative_int(scans_total_raw)
            self.snmp_vars['scansPerformedTotal'].update(scans_total)

            device_count_raw = data.get('lastScanDeviceCount')
            if device_count_raw is None:
                device_count_raw = len(data.get('devices', []))
            device_count = self._to_non_negative_int(device_count_raw)
            self.snmp_vars['lastScanDeviceCount'].update(device_count)

            # Atualizar tabela de dispositivos usando os dados do último scan
            scan_start_dt = parse_timestamp(data.get('lastScanStart'))
            devices = data.get('devices', [])
            self.update_device_table(devices, scan_start_dt)
            
        except Exception as e:
            print(f"[ERRO] Falha ao atualizar dados SNMP: {e}")
    
    def update_device_table(self, devices, scan_start_dt=None):
        """Atualizar tabela de dispositivos com tipos alinhados à MIB"""
        try:
            table = self.snmp_vars['deviceTable']
            table.clear()

            for idx, device in enumerate(devices, start=1):
                row = table.addRow([self.agent.Integer32(idx)])

                ip_value = str(device.get('ip', '0.0.0.0'))
                try:
                    ipaddress.ip_address(ip_value)
                except ValueError:
                    ip_value = "0.0.0.0"
                row.setRowCell(2, self.agent.IpAddress(ip_value))

                mac_value = str(device.get('mac', '')).upper()
                row.setRowCell(3, self.agent.DisplayString(mac_value))

                status_map = {
                    'active': 1,
                    'online': 1,
                    'inactive': 2,
                    'offline': 2,
                    'unresponsive': 3
                }
                status_str = str(device.get('status', 'online')).lower()
                status_value = status_map.get(status_str, 1)
                row.setRowCell(4, self.agent.Integer32(status_value))

                manufacturer = str(device.get('manufacturer', ''))
                row.setRowCell(5, self.agent.DisplayString(manufacturer))

                role = str(device.get('role', ''))
                row.setRowCell(6, self.agent.DisplayString(role))

                first_seen_str = device.get('firstSeen') or device.get('discoveryTime')
                first_seen_dt = parse_timestamp(first_seen_str)
                ticks = self.datetime_to_timeticks(first_seen_dt, scan_start_dt)
                row.setRowCell(7, self.agent.TimeTicks(ticks))

                ttl_value = self._to_non_negative_int(device.get('ttl', 0))
                if ttl_value > 255:
                    ttl_value = 255
                row.setRowCell(8, self.agent.Integer32(ttl_value))

                snmp_name = str(device.get('snmpName', ''))
                row.setRowCell(9, self.agent.DisplayString(snmp_name))

                ports = device.get('openPorts', [])
                if isinstance(ports, list):
                    ports_str = ','.join(str(port) for port in ports)
                else:
                    ports_str = str(ports)
                row.setRowCell(10, self.agent.DisplayString(ports_str))

            if devices:
                print(f"[INFO] Tabela atualizada: {len(devices)} dispositivos")

        except Exception as e:
            print(f"[ERRO] Falha ao atualizar tabela: {e}")
            import traceback
            traceback.print_exc()

    def _to_non_negative_int(self, value):
        """Tentar converter valor para inteiro não negativo."""
        try:
            parsed = int(value)
        except (TypeError, ValueError):
            return 0
        return parsed if parsed >= 0 else 0

    def datetime_to_timeticks(self, dt_value, reference_dt=None):
        """Converter datetime para TimeTicks (centésimos de segundo)."""
        if dt_value is None:
            return 0

        ref_dt = reference_dt or self.start_datetime
        if not isinstance(ref_dt, datetime.datetime):
            ref_dt = self.start_datetime

        delta = dt_value - ref_dt
        seconds = delta.total_seconds()
        if seconds <= 0:
            return 0
        return int(seconds * 100)

    def _coerce_silent_mode(self, value):
        """Normalizar representações de silentMode para 0/1."""
        if isinstance(value, bool):
            return 1 if value else 0

        if isinstance(value, (int, float)):
            return 1 if int(value) != 0 else 0

        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized in {'1', 'true', 'on', 'enabled'}:
                return 1
            if normalized in {'0', 'false', 'off', 'disabled'}:
                return 0

        return None

    def check_control_oids(self):
        """Verificar se OIDs de controle foram modificados via SNMP SET"""
        try:
            # Verificar forceScanTrigger
            trigger = self.snmp_vars['forceScanTrigger'].value()
            if trigger == 1:
                print("[INFO] ⚡ Scan forçado disparado via SNMP!")
                print("[INFO] TODO: Implementar comunicação com main.py")
                # Resetar trigger
                self.snmp_vars['forceScanTrigger'].update(0)
            
            # Verificar targetNetwork (se foi alterado)
            target = self.snmp_vars['targetNetwork'].value()
            # TODO: Implementar sincronização com main.py
            
            # Verificar silentMode (se foi alterado)
            silent = self.snmp_vars['silentMode'].value()
            # TODO: Implementar sincronização com main.py
            
        except Exception as e:
            print(f"[ERRO] Falha ao verificar OIDs de controle: {e}")
    
    def update_thread(self):
        """Thread que atualiza dados SNMP periodicamente"""
        print(f"[INFO] Thread de atualização iniciada (intervalo: {UPDATE_INTERVAL}s)")
        
        iteration = 0
        while self.running:
            try:
                iteration += 1
                
                # Atualizar dados SNMP
                self.update_snmp_data()
                
                # Verificar OIDs de controle
                self.check_control_oids()
                
                # Log periódico (a cada 12 iterações = 1 minuto com intervalo de 5s)
                if iteration % 12 == 0:
                    print(f"[INFO] Thread ativa - {iteration} atualizações realizadas")
                
            except Exception as e:
                print(f"[ERRO] Erro na thread de atualização: {e}")
            
            # Aguardar intervalo
            time.sleep(UPDATE_INTERVAL)
        
        print("[INFO] Thread de atualização encerrada")
    
    def start(self):
        """Iniciar o agente SNMP"""
        print("[INFO] Iniciando agente SNMP...")
        print(f"[INFO] Conectando ao master agent em {MASTER_SOCKET}")
        
        try:
            # Conectar ao snmpd via AgentX
            self.agent.start()
            print("[OK] ✓ Conectado ao snmpd via protocolo AgentX")
            print("[OK] ✓ Agente registrado no master agent")
            
            # Fazer primeira atualização de dados
            print("[INFO] Carregando dados iniciais de status.json...")
            self.update_snmp_data()
            print("[OK] ✓ Dados iniciais carregados")
            
            # Iniciar thread de atualização
            update_thread = threading.Thread(
                target=self.update_thread,
                daemon=True,
                name="SNMPUpdateThread"
            )
            update_thread.start()
            print("[OK] ✓ Thread de atualização iniciada")
            
            # Loop principal - processar requisições SNMP
            print()
            print("=" * 60)
            print("AGENTE SNMP ATIVO - Aguardando requisições...")
            print("Pressione Ctrl+C para encerrar")
            print("=" * 60)
            print()
            
            while self.running:
                # Processar requisições SNMP (bloqueante)
                self.agent.check_and_process(block=True)
                
        except KeyboardInterrupt:
            print()
            print("[INFO] Interrupção recebida (Ctrl+C)")
            self.running = False
            
        except Exception as e:
            print(f"[ERRO] Erro no loop principal: {e}")
            import traceback
            traceback.print_exc()
            self.running = False
            
        finally:
            print("[INFO] Encerrando agente...")
            if self.agent:
                self.agent.shutdown()
            print("[OK] ✓ Agente encerrado corretamente")


# ============================================================================
# FUNÇÃO MAIN
# ============================================================================

def signal_handler(signum, frame):
    """Handler para sinais de sistema (Ctrl+C, SIGTERM)"""
    print()
    print(f"[INFO] Sinal recebido: {signum}")
    sys.exit(0)


def main():
    """Função principal"""
    print()
    print("=" * 60)
    print("     AGENTE SNMP - AUTO-DISCOVERY-MIB")
    print("     Versão 1.0 - Protocolo AgentX")
    print("=" * 60)
    print()
    
    # Registrar handlers de sinais
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Verificar se status.json existe
    if not os.path.exists(STATUS_FILE):
        print(f"[AVISO] ⚠ Arquivo {STATUS_FILE} não encontrado")
        print(f"[INFO] Criando arquivo vazio...")
        with open(STATUS_FILE, 'w') as f:
            json.dump({
                'scannerRunning': False,
                'lastScanStart': '',
                'lastScanDeviceCount': 0,
                    'scansPerformedTotal': 0,
                'lastScanEnd': '',
                'lastScanDuration': 0,
                'currentScanProgress': 0,
                'nextScanInSeconds': 0,
                'targetNetwork': '192.168.1.0/24',
                'devices': []
            }, f, indent=2)
        print(f"[OK] ✓ Arquivo {STATUS_FILE} criado")
    
    # Criar agente
    print("[INFO] Criando agente SNMP...")
    try:
        agent = AutoDiscoveryAgent()
        print("[OK] ✓ Agente criado com sucesso")
    except Exception as e:
        print(f"[ERRO] ✗ Falha ao criar agente: {e}")
        print()
        print("Verifique se:")
        print("  1. snmpd está instalado e rodando")
        print("  2. AgentX está habilitado em /etc/snmp/snmpd.conf")
        print("  3. Porta 705/tcp está acessível")
        print()
        print("Comandos de diagnóstico:")
        print("  sudo systemctl status snmpd")
        print("  sudo ss -tlnp | grep 705")
        print("  grep 'master agentx' /etc/snmp/snmpd.conf")
        print()
        sys.exit(1)
    
    # Registrar OIDs
    print("[INFO] Registrando OIDs da MIB...")
    try:
        agent.register_oids()
        print("[OK] ✓ OIDs registrados")
    except Exception as e:
        print(f"[ERRO] ✗ Falha ao registrar OIDs: {e}")
        sys.exit(1)
    
    # Iniciar agente
    print()
    try:
        agent.start()
    except Exception as e:
        print(f"[ERRO] ✗ Erro durante execução: {e}")
        sys.exit(1)
    
    print()
    print("[OK] ✓ Agente encerrado normalmente")
    sys.exit(0)


if __name__ == '__main__':
    main()
