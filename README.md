# Sliding Window Latency Tracker

Rastreia amostras de latencia dentro de uma janela de tempo deslizante
e calcula percentis EXATOS (p50, p95, p99) sob demanda — a metrica
operacional classica para entender a experiencia real dos usuarios de
um servico, onde a media sozinha esconde problemas que os percentis
altos revelam.

## Funcionalidades

- `record(latency_ms)`: registra uma amostra de latencia no instante
  atual.
- `percentile(p)`: calcula o percentil `p` (0-100) exato das amostras
  dentro da janela, com interpolacao linear entre as amostras ordenadas
  mais proximas.
- `mean()` / `count()`: media e contagem de amostras na janela.

## Problema resolvido

A latencia media de um servico pode ser enganosamente boa mesmo quando
uma fracao significativa das requisicoes tem uma experiencia ruim: uma
media de 50ms pode coexistir com 5% das requisicoes levando mais de 2
segundos, e a media sozinha nunca revelaria isso — ela e dominada pela
maioria das requisicoes rapidas. Percentis altos (p95, p99) mostram
exatamente essa "cauda" de latencia que afeta uma fracao real, mas
minoritaria, dos usuarios. Este rastreador calcula percentis EXATOS
(nao aproximados por um histograma) dentro de uma janela de tempo
recente, dando visibilidade precisa sobre a latencia atual do servico
sem o custo de reter todo o historico indefinidamente.

## Arquitetura

- `src/latency_tracker/tracker.py` —
  `SlidingWindowLatencyTracker`: mantem uma `deque` de amostras
  brutas `(timestamp, latencia)`, podada a cada operacao; `percentile()`
  ordena as amostras atuais e interpola linearmente entre os dois
  vizinhos mais proximos do rank fracionario pedido — o mesmo metodo
  usado por `numpy.percentile` com interpolacao linear.

## Instalacao

```powershell
pip install -r requirements.txt
```

## Uso

```python
from latency_tracker.tracker import SlidingWindowLatencyTracker
import time

tracker = SlidingWindowLatencyTracker(window_seconds=300, clock=time.time)

inicio = time.time()
processar_requisicao()
tracker.record((time.time() - inicio) * 1000)

print(f"p50: {tracker.percentile(50):.1f}ms, p99: {tracker.percentile(99):.1f}ms")
```

## Testes

```powershell
pytest -v
```

12 testes cobrindo ausencia de amostras, amostra unica, mediana de uma
distribuicao conhecida, p0/p100 como minimo/maximo, interpolacao entre
amostras, media, exclusao de amostras fora da janela, contagem
refletindo a janela, deteccao de outlier de cauda via percentil alto,
latencia negativa, percentil invalido e janela invalida.

## Limitacoes conhecidas

- Mantem amostras brutas em memoria, com uso proporcional ao volume de
  requisicoes na janela; para volumes muito altos (todo o trafego de um
  datacenter), uma estrutura de histograma com memoria limitada seria
  mais apropriada, ao custo de precisao aproximada.
- `percentile()` reordena todas as amostras a cada chamada (O(n log n));
  para chamadas muito frequentes sobre uma janela grande, isso tem custo
  computacional relevante.

## Licenca

MIT
