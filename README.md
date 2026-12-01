# HelpDesk TI · Microsserviços

Sistema de chamados de TI (abrir, atribuir, resolver e fechar chamados, com controle de SLA e inventário de equipamentos).
Este projeto é a migração do monólito original para **microsserviços**, feita como atividade individual de Arquitetura de Software.

Aluno: Gabriel · Repositório: <https://github.com/M-GabrielDev/helpdesk-microsservicos-gabriel>

## Arquitetura

```mermaid
flowchart LR
    Tela[Tela do HelpDesk] --> GW[API Gateway :8000]
    GW -->|/auth, /usuarios| SU[Serviço de Usuários]
    GW -->|/ativos| SI[Serviço de Inventário]
    GW -->|/chamados| SC[Serviço de Chamados]
    SC -->|HTTP + token| SU
    SC -->|HTTP + token| SI
    SU --> DU[(Banco de usuários)]
    SI --> DI[(Banco de inventário)]
    SC --> DC[(Banco de chamados)]
```

| Serviço | Responsabilidade | Banco |
|---|---|---|
| **Gateway** (porta 8000) | Único ponto de entrada. Serve a tela e encaminha cada rota ao serviço certo | nenhum |
| **Usuários** | Login (emite o token JWT) e cadastro de usuários | `usuarios.db` |
| **Inventário** | Cadastro dos ativos de TI (computadores, impressoras...) | `inventario.db` |
| **Chamados** | Ciclo de vida do chamado, SLA, comentários e painel | `chamados.db` |

Roteamento do gateway:

| Rota | Serviço |
|---|---|
| `/auth/*`, `/usuarios/*` | Usuários |
| `/ativos/*` | Inventário |
| `/chamados/*` | Chamados |
| `/saude` | O próprio gateway (mostra quais serviços estão no ar) |
| `/`, `/app.js`, `/estilo.css` | Tela do HelpDesk |

## Como rodar

Pré-requisitos: Docker e Docker Compose.

1. Crie o arquivo `.env` a partir do exemplo e preencha o `JWT_SEGREDO` (mínimo de 32 caracteres):

   ```powershell
   # Windows (PowerShell)
   Copy-Item .env.example .env
   -join ((48..57)+(65..90)+(97..122) | Get-Random -Count 48 | ForEach-Object {[char]$_})
   ```

   ```bash
   # Linux / macOS
   cp .env.example .env
   python3 -c "import secrets; print(secrets.token_urlsafe(48))"
   ```

   Copie o texto gerado para a linha `JWT_SEGREDO=` do arquivo `.env`.

2. Suba tudo com um comando:

   ```bash
   docker compose up --build
   ```

3. Abra <http://localhost:8000>.

Para parar: `docker compose down` (use `docker compose down -v` para apagar também os bancos).

### Usuários de exemplo

Senha de todos: `Helpdesk2026`

| E-mail | Perfil |
|---|---|
| `admin@empresa.com` | admin |
| `ana@empresa.com` | solicitante |
| `bruno@empresa.com` | solicitante |
| `carla@empresa.com` | técnico |
| `diego@empresa.com` | técnico |

## Decisões de arquitetura

**Um banco por serviço, sem chave estrangeira entre eles.**
O Chamados guarda apenas os ids de solicitante, técnico e ativo. Quando precisa confirmar que o ativo existe ou que o usuário é técnico, pergunta ao serviço dono do dado por HTTP. Assim cada serviço pode mudar o seu banco sem afetar os outros.

**O token JWT carrega o id e o perfil do usuário.**
Só o serviço de Usuários faz login e consulta o banco de usuários. Inventário e Chamados apenas **validam o token** e leem o perfil dele, então não dependem do banco de usuários para autorizar uma requisição.

**O token é repassado nas chamadas entre serviços.**
Quando o Chamados consulta o Inventário ou o Usuários, ele envia o mesmo `Authorization: Bearer ...` do usuário. Os serviços não aceitam chamadas anônimas nem de "confiança" entre si.

**Os dados de exemplo são criados por cada serviço no seu próprio banco.**
Os ids são fixos e coerentes entre os serviços (por exemplo, Carla é o usuário 4 e o chamado de exemplo está atribuído a ela).

## Tratamento de falhas

- Toda chamada entre serviços tem **timeout de 3 segundos** (`TIMEOUT_SEGUNDOS`).
- Se o serviço chamado não responde, o cliente recebe **503** com uma mensagem clara, por exemplo: `Serviço de inventário indisponível. Tente novamente em instantes.`
- O gateway também responde **503** quando o serviço de destino está fora do ar.
- A falha é isolada: com o Inventário parado, login, listagem e atualização de chamados continuam funcionando. Só abrir chamado **com equipamento** falha, porque é o único caso que precisa do Inventário.

Para ver isso funcionando:

```bash
docker compose stop inventario     # derruba o Inventário
docker compose start inventario    # volta ao normal
```

## Segurança

- **Token conferido em todos os serviços.** Nenhum serviço confia no gateway para autenticar.
- **Permissões por perfil mantidas** (admin, técnico, solicitante), aplicadas em cada serviço.
- **Segredos fora do código.** O `JWT_SEGREDO` vem do `.env` (que não vai para o Git) e é obrigatório: o serviço se recusa a iniciar sem ele ou com menos de 32 caracteres. Antes, cada processo gerava um segredo aleatório, o que quebraria os tokens entre serviços.
- **Só o gateway publica porta**, e apenas em `127.0.0.1`. Usuários, Inventário e Chamados usam `expose` e só são acessíveis dentro da rede do Docker.
- **Menor privilégio:** só os três serviços de negócio recebem o `JWT_SEGREDO`. O gateway não precisa dele e não o recebe.
- **Contêineres endurecidos:** sistema de arquivos somente leitura (com `/tmp` em memória e o banco em volume), `no-new-privileges` e todas as capabilities removidas.
- Cabeçalhos de segurança (CSP, `X-Frame-Options`, `nosniff`...) e limite de tamanho de requisição aplicados no gateway e nos serviços.
- O gateway rejeita caminhos com `..`.

## Bônus

- **Rota de saúde:** cada serviço tem `GET /saude`, e o gateway mostra quais estão no ar em `http://localhost:8000/saude`.

## Limitações conhecidas

- **Usuário desativado continua válido até o token expirar** (60 minutos), porque Inventário e Chamados não consultam o banco de usuários a cada requisição. A alternativa seria consultar o serviço de Usuários a cada chamada, trocando segurança imediata por mais acoplamento e latência.
- **O segredo do JWT é compartilhado** entre os serviços (assinatura simétrica), então qualquer um deles poderia emitir tokens. Uma evolução natural é assinar com chave privada no serviço de Usuários e validar com a chave pública nos demais.
- **Notificações:** no monólito eram gravadas no mesmo banco. Hoje o Chamados apenas registra o evento no log (`eventos.py`). A evolução prevista é publicar eventos (`ChamadoAberto`, `ChamadoAtribuido`, `ChamadoResolvido`) em um broker como Redis e ter um serviço de Notificações que os consome, sem que uma falha nele impeça a abertura de chamados.
- A comunicação entre Chamados, Usuários e Inventário é **síncrona** (HTTP), então o Chamados depende deles estarem no ar para as operações que os consultam.

## Estrutura do projeto

```
.
├── docker-compose.yml     # sobe gateway e os 3 serviços, um volume (banco) por serviço
├── .env.example           # modelo do .env (JWT_SEGREDO)
├── gateway/               # API Gateway + tela (web/)
├── usuarios/              # serviço de Usuários (auth + cadastro)
├── inventario/            # serviço de Inventário
├── chamados/              # serviço de Chamados (chama Usuários e Inventário por HTTP)
├── app/                   # código original do monólito, mantido como referência
└── DESAFIO.md             # enunciado da atividade
```

## O que mudou em relação ao monólito

| Antes (monólito) | Agora (microsserviços) |
|---|---|
| Um processo e um banco | Três serviços, cada um com seu banco, mais o gateway |
| Módulos chamavam funções uns dos outros | Chamados consulta Usuários e Inventário por HTTP, com timeout e erro 503 |
| Chaves estrangeiras entre tabelas | Apenas ids; a validação é feita pelo serviço dono do dado |
| Usuário carregado do banco a cada requisição | Usuário lido do token JWT |
| Segredo aleatório se não definido | Segredo obrigatório e igual em todos os serviços |
| Uma porta publicada | Só o gateway publica porta |
