# Arquitetura de Software e Engenharia Mecatrônica
## UR3 Robotic Manipulator Simulation

**Projeto:** Integração Python + CoppeliaSim para estudo e evolução do controle de um manipulador UR3  
**Documento:** `architecture.md`  
**Versão:** 1.0  
**Status:** Arquitetura de referência — parte implementada, parte proposta  
**Contexto:** VisionSync AI · Robótica · Automação · Engenharia de Software

---

## 1. Propósito do documento

Este documento descreve a arquitetura técnica do projeto, registra o que existe no código recebido, identifica limitações e define uma arquitetura-alvo para evoluir a integração em direção a uma aplicação de manipulação robótica.

A documentação separa explicitamente:

- **Estado atual:** comportamento comprovado pela inspeção dos arquivos do projeto.
- **Proposta arquitetural:** componentes e capacidades recomendados para etapas futuras.
- **Pontos a validar:** decisões que dependem da cena do CoppeliaSim, da versão da API ou de testes de execução.

> **Regra de engenharia:** uma capacidade descrita como planejada não deve ser apresentada como implementada ou validada.

## 2. Resumo executivo

O pacote original contém uma aplicação Python pequena que utiliza a **Legacy Remote API** do CoppeliaSim para tentar estabelecer uma conexão TCP/IP e solicitar os identificadores de duas articulações do UR3:

- `UR3_joint1`
- `UR3_joint2`

Também contém os módulos `sim.py` e `simConst.py`, além da biblioteca nativa `remoteApi.dll`.

A implementação é um ponto de partida de integração, não um controlador robótico completo. Não foram encontrados no pacote original:

- arquivo de cena do CoppeliaSim (`.ttt`);
- controle dos seis eixos;
- planejamento de trajetória;
- controle de ferramenta ou garra;
- câmera ou processamento de imagens;
- lógica de Pick and Place;
- testes automatizados;
- configuração reproduzível do ambiente.

A arquitetura proposta evolui o código em módulos independentes, com responsabilidades explícitas, tratamento de falhas, observabilidade e testes em simulação antes de qualquer consideração de operação física.

## 3. Objetivos e não objetivos

### 3.1 Objetivos

1. Estabelecer comunicação confiável entre Python e CoppeliaSim.
2. Identificar e validar os objetos necessários na cena.
3. Isolar a API do simulador da lógica de negócio.
4. Evoluir para controle dos eixos do manipulador.
5. Preparar a arquitetura para cinemática, planejamento e sensores.
6. Permitir testes repetíveis e diagnóstico de falhas.
7. Manter documentação técnica alinhada à implementação real.

### 3.2 Não objetivos da versão atual

A versão atual não pretende:

- controlar um robô físico;
- garantir segurança funcional industrial;
- executar Pick and Place;
- detectar objetos por câmera;
- calcular cinemática inversa;
- executar planejamento de trajetória;
- utilizar IA para decidir movimentos.

Esses itens podem integrar versões futuras, após projeto, implementação e validação específicos.

## 4. Evidências do pacote analisado

| Artefato | Papel identificado | Observação |
|---|---|---|
| `aula_manipulador.py` | Script principal | Conecta e solicita dois handles |
| `sim.py` | Wrapper Python | Usa `ctypes` para carregar a biblioteca nativa |
| `simConst.py` | Constantes da API | Define códigos e constantes da Remote API |
| `remoteApi.dll` | Biblioteca nativa | Binário para ambiente Windows |
| `__pycache__/` | Cache Python | Artefato gerado; não deve ser versionado |

O pacote original não inclui uma cena `.ttt`, arquivos de configuração do servidor, documentação de instalação ou evidência de uma execução conectada ao simulador.

### 4.1 Comportamento observado no script original

O fluxo implementado é:

1. Importar `sim`.
2. Encerrar conexões existentes com `sim.simxFinish(-1)`.
3. Tentar conectar a `127.0.0.1`, porta `19999`.
4. Solicitar o handle de `UR3_joint1`.
5. Solicitar o handle de `UR3_joint2`.

O script original verifica `clientID == 0`. Na Legacy Remote API, o identificador `-1` indica falha de conexão; portanto, a condição deve ser corrigida para verificar `clientID != -1`.

O código também reutiliza `returnCode` e não valida individualmente o resultado de cada solicitação de handle. Isso deve ser corrigido antes de ampliar o controle.

## 5. Arquitetura atual

### 5.1 Diagrama de contexto

```mermaid
flowchart LR
    DEV[Desenvolvedor] --> APP[Script Python<br/>aula_manipulador.py]
    APP --> WRAPPER[sim.py<br/>Wrapper Legacy Remote API]
    WRAPPER --> NATIVE[remoteApi.dll]
    NATIVE <-->|TCP/IP<br/>127.0.0.1:19999| SIM[CoppeliaSim]
    SIM --> SCENE[Cena contendo UR3]
    SCENE --> JOINTS[UR3_joint1<br/>UR3_joint2]
```

### 5.2 Sequência atual de comunicação

```mermaid
sequenceDiagram
    participant P as Python
    participant W as sim.py
    participant D as remoteApi.dll
    participant C as CoppeliaSim

    P->>W: simxFinish(-1)
    W->>D: Encerrar conexões anteriores
    P->>W: simxStart(host, port, ...)
    W->>D: Abrir conexão
    D->>C: TCP/IP localhost:19999
    C-->>D: Resultado da conexão
    D-->>W: clientID ou -1
    W-->>P: clientID
    alt Conexão válida
        P->>W: simxGetObjectHandle(UR3_joint1)
        W->>D: Solicitar handle
        D->>C: Buscar objeto na cena
        C-->>P: Código de retorno e handle
        P->>W: simxGetObjectHandle(UR3_joint2)
        W->>D: Solicitar handle
        D->>C: Buscar objeto na cena
        C-->>P: Código de retorno e handle
    else Falha
        P->>P: Registrar erro e encerrar fluxo
    end
```

### 5.3 Limites da arquitetura atual

A lógica de aplicação está diretamente acoplada ao wrapper `sim.py`. Não há uma camada de domínio, serviço de conexão, controlador de articulações ou abstração de sensores.

Essa simplicidade é aceitável para um experimento inicial, mas dificulta testes isolados, substituição da API e evolução segura.

## 6. Arquitetura-alvo proposta

A arquitetura-alvo utiliza separação por responsabilidades. Ela é uma proposta de evolução, não uma descrição de funcionalidades já disponíveis.

### 6.1 Visão em camadas

```mermaid
flowchart TB
    subgraph APP["Camada de aplicação"]
        CLI[CLI / Interface]
        USECASE[Casos de uso]
    end

    subgraph DOMAIN["Camada de domínio"]
        ROBOT[Modelo do manipulador]
        JOINT[Estado e comandos das juntas]
        MOTION[Movimentos e trajetórias]
        TASK[Tarefas de manipulação]
    end

    subgraph SERVICES["Serviços de engenharia"]
        SESSION[Gerenciador de sessão]
        VALID[Validação de cena e objetos]
        SAFETY[Guardas e limites de operação]
        TELEMETRY[Logs e métricas]
    end

    subgraph ADAPTERS["Adaptadores"]
        PORT[Porta de comunicação do simulador]
        CAMERA[Adaptador de câmera]
        SENSOR[Adaptadores de sensores]
    end

    subgraph INFRA["Infraestrutura externa"]
        REMOTE[Legacy Remote API ou API futura]
        COPPELIA[CoppeliaSim]
        UR[Modelo UR3 e cena]
    end

    CLI --> USECASE
    USECASE --> ROBOT
    USECASE --> MOTION
    USECASE --> SESSION
    USECASE --> VALID
    USECASE --> SAFETY
    USECASE --> TELEMETRY
    SESSION --> PORT
    VALID --> PORT
    ROBOT --> PORT
    MOTION --> ROBOT
    PORT --> REMOTE
    REMOTE <--> COPPELIA
    COPPELIA --> UR
    CAMERA --> PORT
    SENSOR --> PORT
```

### 6.2 Responsabilidade dos módulos

| Módulo | Responsabilidade | Estado |
|---|---|---|
| Application / CLI | Inicializar casos de uso e receber parâmetros | Futuro |
| Robot Model | Representar o UR3, suas juntas e estado | Futuro |
| Connection Manager | Abrir, validar e fechar sessão | Parcial / precisa refatoração |
| Scene Validator | Verificar nomes e existência dos objetos | Futuro |
| Joint Controller | Ler e enviar comandos às juntas | Futuro |
| Motion Planner | Gerar trajetórias válidas | Futuro |
| Sensor Manager | Centralizar leitura de sensores | Futuro |
| Vision Pipeline | Processar imagens e estimar alvos | Futuro |
| Safety Guards | Validar limites e condições antes de comandos | Futuro |
| Telemetry | Logs, tempos, falhas e estado operacional | Futuro |
| Simulator Adapter | Isolar detalhes da API do CoppeliaSim | Wrapper atual existe; abstração futura |

## 7. Modelo do manipulador e convenções

O UR3 é um manipulador articulado de seis eixos. A arquitetura futura deve representar cada articulação por um identificador lógico, nome de objeto na cena, unidade, limites e estado.

**Atenção:** o pacote recebido só solicita dois nomes de articulação. Os nomes das demais juntas, limites, convenções de sinal, unidades e configuração do modelo devem ser confirmados na cena real e na documentação do modelo utilizado.

### 7.1 Modelo lógico proposto

```python
from dataclasses import dataclass

@dataclass(frozen=True)
class JointConfig:
    logical_name: str
    scene_object_name: str
    unit: str = "rad"

@dataclass
class JointState:
    position: float | None = None
    target_position: float | None = None
    velocity: float | None = None
    valid: bool = False
```

O exemplo é uma proposta de modelagem. Não faz parte do código original.

### 7.2 Unidades e coordenadas

A implementação futura deve documentar explicitamente:

- unidade angular utilizada pela API;
- unidade de distância da cena;
- sistema de coordenadas de referência;
- orientação dos eixos;
- posição e orientação da base do robô;
- frame da ferramenta;
- frame da câmera, quando existir.

Conversões implícitas entre graus e radianos devem ser evitadas. As unidades devem ser verificadas na API e no modelo efetivamente utilizado.

## 8. Comunicação e integração com o simulador

### 8.1 Configuração atual conhecida

| Parâmetro | Valor observado |
|---|---|
| Host | `127.0.0.1` |
| Porta | `19999` |
| API | Legacy Remote API |
| Wrapper | `sim.py` |
| Biblioteca nativa | `remoteApi.dll` |
| Objetos solicitados | `UR3_joint1`, `UR3_joint2` |

Esses parâmetros descrevem o script recebido. A disponibilidade do servidor e a compatibilidade da API ainda precisam ser verificadas no ambiente de execução.

### 8.2 Regras de integração

1. Não considerar a conexão válida apenas porque a chamada não lançou exceção.
2. Validar `clientID` contra `-1`.
3. Validar o código de retorno de cada chamada.
4. Validar se cada handle foi obtido antes de utilizá-lo.
5. Tratar timeout e perda de conexão.
6. Evitar encerrar conexões de outros clientes sem necessidade.
7. Encerrar a sessão criada pela aplicação em bloco de finalização (`finally`).
8. Não enviar comandos se a sessão ou a cena estiverem em estado inválido.

### 8.3 Exemplo de validação da conexão

```python
import sim

client_id = sim.simxStart(
    "127.0.0.1",
    19999,
    True,
    True,
    2000,
    5
)

if client_id == -1:
    raise ConnectionError(
        "Não foi possível conectar ao CoppeliaSim."
    )

try:
    print(f"Conectado ao CoppeliaSim. clientID={client_id}")

    result, joint_handle = sim.simxGetObjectHandle(
        client_id,
        "UR3_joint1",
        sim.simx_opmode_blocking
    )

    if result != sim.simx_return_ok:
        raise RuntimeError(
            f"Falha ao obter UR3_joint1. returnCode={result}"
        )

    print(f"Handle da junta obtido: {joint_handle}")

finally:
    sim.simxFinish(client_id)
```

Este trecho é uma referência de tratamento de conexão e handle. A compatibilidade deve ser testada com a versão concreta do wrapper e do simulador. O exemplo não implementa controle de movimento.

## 9. Ciclo de vida operacional proposto

```mermaid
stateDiagram-v2
    [*] --> STOPPED
    STOPPED --> CONNECTING: iniciar aplicação
    CONNECTING --> CONNECTED: conexão válida
    CONNECTING --> ERROR: timeout ou falha
    CONNECTED --> VALIDATING: validar cena
    VALIDATING --> READY: objetos obrigatórios encontrados
    VALIDATING --> ERROR: objeto ausente ou inválido
    READY --> RUNNING: iniciar caso de uso
    RUNNING --> READY: operação concluída
    RUNNING --> ERROR: falha de comunicação ou execução
    ERROR --> STOPPED: limpeza e encerramento
    READY --> STOPPED: desligamento
    CONNECTED --> STOPPED: desligamento
    STOPPED --> [*]
```

O estado `RUNNING` representa uma etapa futura, pois o código atual não executa tarefas de movimentação.

## 10. Segurança e confiabilidade

Mesmo em simulação, comandos robóticos devem ser tratados com disciplina de engenharia. A simulação ajuda a testar lógica, mas não substitui análise de risco, validação de hardware, controles de segurança ou certificação para operação industrial.

### 10.1 Guardas recomendadas antes de comandos

- Sessão de comunicação válida.
- Cena carregada e identificada.
- Handle da junta válido.
- Tipo de junta compatível com o comando.
- Unidade e limites conhecidos.
- Valor de comando finito (`NaN` e infinito rejeitados).
- Velocidade e aceleração dentro dos limites configurados.
- Estado da simulação compatível com a operação.
- Ausência de condição de falha latente.

### 10.2 Tratamento de falhas

| Falha | Detecção | Resposta recomendada |
|---|---|---|
| Servidor indisponível | Falha ao conectar | Não iniciar a operação; registrar host e porta |
| Timeout | Código de retorno/tempo excedido | Interromper fluxo e diagnosticar sessão |
| Objeto inexistente | Falha ao obter handle | Informar nome ausente; não enviar comando |
| DLL incompatível | Falha ao carregar ou símbolo ausente | Verificar SO, arquitetura e versão |
| Cena incorreta | Validação de objetos falha | Solicitar cena/modelo correto |
| Desconexão durante operação | Erro nas chamadas | Interromper comandos e entrar em estado de falha |
| Comando fora do limite | Validação local | Rejeitar antes de enviar à API |

**Limite importante:** uma rotina de software em simulação não deve ser confundida com uma função de parada de emergência certificada.

## 11. Observabilidade e diagnóstico

A aplicação deve produzir mensagens úteis no console e, futuramente, logs estruturados.

### 11.1 Eventos recomendados

- `application.started`
- `simulator.connection.started`
- `simulator.connection.succeeded`
- `simulator.connection.failed`
- `scene.validation.started`
- `scene.object.found`
- `scene.object.missing`
- `robot.initialization.completed`
- `robot.initialization.failed`
- `application.shutdown`

### 11.2 Campos recomendados para logs

| Campo | Exemplo |
|---|---|
| timestamp | Data/hora ISO 8601 |
| level | INFO, WARNING, ERROR |
| component | connection_manager |
| event | simulator.connection.failed |
| host | 127.0.0.1 |
| port | 19999 |
| client_id | Identificador ou `null` |
| return_code | Código retornado pela API |
| message | Descrição objetiva |

Não registrar credenciais, tokens ou dados sensíveis nos logs.

## 12. Testes e estratégia de validação

### 12.1 Pirâmide de testes proposta

```mermaid
flowchart TB
    E2E["Testes de integração ponta a ponta<br/>Python + CoppeliaSim + cena UR3"]
    INT["Testes de integração<br/>Wrapper, conexão, handles e comandos"]
    UNIT["Testes unitários<br/>Validação, configuração, domínio e conversões"]
    UNIT --> INT
    INT --> E2E
```

### 12.2 Casos de teste prioritários

| ID | Cenário | Resultado esperado |
|---|---|---|
| CON-001 | Servidor disponível | Conexão aceita com `clientID != -1` |
| CON-002 | Servidor indisponível | Erro claro e encerramento controlado |
| CON-003 | Porta incorreta | Falha identificada sem prosseguir |
| SCN-001 | `UR3_joint1` existe | Handle obtido e retorno validado |
| SCN-002 | Nome de junta incorreto | Falha explícita de validação |
| SCN-003 | Cena sem UR3 | Inicialização bloqueada |
| API-001 | DLL não encontrada | Diagnóstico de dependência |
| API-002 | DLL incompatível | Erro de carregamento/símbolo registrado |
| LIF-001 | Encerramento normal | Sessão criada pela aplicação fechada |
| LIF-002 | Exceção durante inicialização | Limpeza executada |

### 12.3 Critérios mínimos para considerar a integração inicial validada

- [ ] Ambiente e versões documentados.
- [ ] Servidor Remote API configurado.
- [ ] Conexão válida confirmada.
- [ ] Cena UR3 identificada.
- [ ] Nomes dos objetos confirmados.
- [ ] Handles obtidos com retorno de sucesso.
- [ ] Falha de conexão testada.
- [ ] Falha de objeto inexistente testada.
- [ ] Encerramento controlado testado.

## 13. Estrutura de diretórios recomendada

```text
ur3-robotic-manipulator/
│
├── README.md
├── architecture.md
├── requirements.txt
├── .gitignore
│
├── src/
│   └── ur3_simulation/
│       ├── __init__.py
│       ├── aula_manipulador.py
│       ├── application/
│       ├── domain/
│       ├── infrastructure/
│       └── config/
│
├── vendor/
│   └── coppeliasim_legacy_remote_api/
│       ├── sim.py
│       ├── simConst.py
│       ├── remoteApi.dll
│       └── README.md
│
├── scenes/
│   └── README.md
│
├── docs/
│   ├── architecture.md
│   ├── decisions/
│   └── test-plan.md
│
└── tests/
    ├── unit/
    └── integration/
```

A estrutura acima é a organização-alvo. Os diretórios internos ainda não implementados devem ser criados conforme a evolução do código, sem criar módulos vazios apenas para aparentar completude.

### 13.1 Política para dependências nativas

`remoteApi.dll` não é uma dependência Python instalável por `pip`. Ela é uma biblioteca nativa carregada pelo wrapper `sim.py`.

Antes de publicar o repositório, verificar:

- licença e permissão de redistribuição;
- versão de origem;
- arquitetura (32 ou 64 bits);
- compatibilidade com o Python e o CoppeliaSim usados;
- procedimento para obter a biblioteca caso ela não possa ser distribuída.

## 14. Decisões arquiteturais e pontos em aberto

### ADR-001 — Manter a integração existente antes de modernizar

**Contexto:** o projeto recebido utiliza a Legacy Remote API.

**Decisão inicial:** corrigir e validar a integração existente antes de realizar uma migração.

**Motivo:** reduzir mudanças simultâneas e obter uma linha de base funcional.

**Reavaliação:** estudar a ZeroMQ Remote API ou outra interface suportada pela versão do CoppeliaSim adotada.

### ADR-002 — Isolar o simulador atrás de um adaptador

**Contexto:** a lógica atual importa diretamente `sim.py`.

**Decisão proposta:** criar uma interface interna para comunicação com o simulador.

**Benefício:** permitir testes com mocks e reduzir o acoplamento ao fornecedor/API.

### ADR-003 — Validar a cena antes de habilitar tarefas

**Contexto:** os nomes dos objetos são dependentes da cena.

**Decisão proposta:** executar uma validação de cena na inicialização e bloquear tarefas quando objetos obrigatórios estiverem ausentes.

### Pontos que precisam de confirmação

- Qual versão do CoppeliaSim será utilizada?
- Qual versão de Python e arquitetura do Windows?
- O servidor da Legacy Remote API está configurado na porta 19999?
- Qual cena e modelo UR3 serão adotados?
- Os nomes das seis juntas seguem qual convenção?
- Haverá garra? Qual modelo e interface de controle?
- A câmera será simulada no CoppeliaSim ou externa?
- O objetivo é acadêmico, demonstração técnica ou protótipo de produto?

## 15. Roadmap técnico

### Etapa 0 — Baseline e reprodutibilidade

- [ ] Registrar versões de Python, CoppeliaSim e sistema operacional.
- [ ] Confirmar a origem e compatibilidade da DLL.
- [ ] Obter ou criar uma cena UR3 `.ttt`.
- [ ] Documentar a configuração do servidor.
- [ ] Reproduzir a conexão em ambiente limpo.

### Etapa 1 — Conexão robusta

- [ ] Corrigir a condição de conexão.
- [ ] Validar códigos de retorno.
- [ ] Implementar encerramento controlado.
- [ ] Validar os objetos obrigatórios.
- [ ] Adicionar logs e testes de falha.

### Etapa 2 — Estado e controle das juntas

- [ ] Confirmar os seis nomes de juntas.
- [ ] Modelar configuração e estado de cada junta.
- [ ] Ler posição das juntas.
- [ ] Enviar comandos de posição/velocidade conforme suporte e configuração.
- [ ] Validar limites e unidades.
- [ ] Testar somente em simulação.

### Etapa 3 — Cinemática e movimento

- [ ] Definir frames e convenções.
- [ ] Implementar ou integrar cinemática direta.
- [ ] Implementar ou integrar cinemática inversa.
- [ ] Planejar trajetórias.
- [ ] Validar colisões e singularidades no contexto do simulador.

### Etapa 4 — Manipulação e percepção

- [ ] Selecionar e integrar uma garra simulada.
- [ ] Integrar câmera.
- [ ] Implementar captura e processamento de imagens.
- [ ] Calibrar relação entre câmera e robô.
- [ ] Estimar posição de objetos.
- [ ] Desenvolver fluxo de Pick and Place.

### Etapa 5 — Inteligência e avaliação

- [ ] Avaliar técnicas de IA adequadas ao problema.
- [ ] Comparar resultados com uma linha de base determinística.
- [ ] Medir taxa de sucesso, tempo de ciclo e falhas.
- [ ] Criar cenários de teste repetíveis.
- [ ] Documentar limitações e condições de uso.

## 16. Métricas de sucesso propostas

As métricas abaixo ainda não foram medidas. Devem ser definidas e coletadas quando as funcionalidades correspondentes existirem.

| Métrica | O que avalia |
|---|---|
| Taxa de conexão bem-sucedida | Confiabilidade da conexão |
| Taxa de inicialização da cena | Reprodutibilidade do ambiente |
| Taxa de comandos aceitos | Qualidade da comunicação e validação |
| Erro de posição | Diferença entre posição desejada e observada |
| Tempo de ciclo | Duração de uma tarefa completa |
| Taxa de sucesso de Pick and Place | Confiabilidade da manipulação |
| Taxa de colisões | Segurança do planejamento em simulação |
| Recuperação após falha | Robustez operacional |

Não definir metas numéricas sem medições de referência e condições de teste documentadas.

## 17. Riscos técnicos

| Risco | Consequência | Mitigação |
|---|---|---|
| API legada incompatível | Falha de comunicação | Fixar e documentar versões; avaliar migração |
| DLL incompatível | Falha no carregamento | Validar arquitetura e dependências nativas |
| Cena divergente | Handles inválidos | Validar nomes e versão da cena |
| Unidade ou frame incorreto | Movimento inesperado | Documentar e testar convenções |
| Planejamento inadequado | Colisão ou trajetória inviável | Simulação, limites e validação |
| Visão sem calibração | Posição incorreta do alvo | Calibração e avaliação de erro |
| Confundir simulação com segurança física | Risco em implantação real | Processo de validação e análise de risco independente |

## 18. Glossário

| Termo | Significado |
|---|---|
| CoppeliaSim | Ambiente de simulação robótica |
| UR3 | Manipulador robótico industrial colaborativo de seis eixos |
| Remote API | Interface de comunicação externa com o simulador |
| Legacy Remote API | Interface legada utilizada pelo código recebido |
| Handle | Identificador de um objeto dentro da cena |
| Joint | Articulação do manipulador |
| Cinemática direta | Cálculo da pose a partir das juntas |
| Cinemática inversa | Cálculo das juntas para alcançar uma pose |
| Trajetória | Sequência planejada de estados/movimentos |
| Pick and Place | Operação de pegar e posicionar objetos |
| Frame | Sistema de coordenadas de referência |

## 19. Referências técnicas

Consultar a documentação oficial correspondente à versão efetivamente instalada:

- CoppeliaSim: https://www.coppeliarobotics.com/
- Documentação CoppeliaSim: https://manual.coppeliarobotics.com/
- Universal Robots: https://www.universal-robots.com/
- Python: https://docs.python.org/3/
- OpenCV (possível etapa futura): https://docs.opencv.org/

A documentação da Legacy Remote API deve ser conferida especificamente, pois interfaces, métodos de instalação e compatibilidade variam entre versões.

---

## 20. Conclusão de engenharia

O projeto parte de uma integração simples entre Python e CoppeliaSim, com tentativa de conexão e consulta de duas articulações do UR3.

O primeiro objetivo de engenharia não é adicionar IA ou movimento imediatamente: é tornar a integração reproduzível, observável e confiável. Com uma cena conhecida, versões documentadas, conexão validada e testes de falha, será possível evoluir com segurança para controle das juntas, planejamento, sensores e manipulação.

A arquitetura proposta preserva o experimento original e cria um caminho incremental para uma plataforma de desenvolvimento em robótica simulada.

**VisionSync AI — Inteligência Artificial, Robótica e Engenharia.**
