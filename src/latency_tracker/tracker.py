import math
from collections import deque
from typing import Callable, Deque, Optional, Tuple


class SlidingWindowLatencyTracker:
    """Rastreia amostras de latencia dentro de uma janela de tempo
    deslizante e calcula percentis EXATOS (p50, p95, p99, etc.) sob
    demanda -- a metrica operacional classica para entender a
    experiencia real dos usuarios de um servico, onde a MEDIA esconde
    problemas que os percentis altos revelam (uma media de 50ms pode
    coexistir com 5% das requisicoes levando mais de 2 segundos, e a
    media sozinha nunca mostraria isso).

    Ao contrario de uma estrutura de histograma com memoria limitada
    (que aproxima percentis agrupando valores em faixas), este
    rastreador mantem as amostras BRUTAS dentro da janela e ordena sob
    demanda para calcular o percentil exato -- uma troca deliberada de
    simplicidade e precisao por uso de memoria proporcional ao volume de
    requisicoes na janela, adequada quando esse volume e moderado (ex:
    latencia de um endpoint especifico, nao de todo o trafego de um
    datacenter).
    """

    def __init__(self, window_seconds: float, clock: Callable[[], float] = None):
        if window_seconds <= 0:
            raise ValueError("window_seconds deve ser positivo")
        self._window_seconds = window_seconds
        self._clock = clock or (lambda: 0.0)
        self._samples: Deque[Tuple[float, float]] = deque()  # (timestamp, latencia_ms)

    def _prune(self) -> None:
        cutoff = self._clock() - self._window_seconds
        while self._samples and self._samples[0][0] < cutoff:
            self._samples.popleft()

    def record(self, latency_ms: float) -> None:
        if latency_ms < 0:
            raise ValueError("latency_ms nao pode ser negativa")
        self._prune()
        self._samples.append((self._clock(), latency_ms))

    def count(self) -> int:
        self._prune()
        return len(self._samples)

    def mean(self) -> Optional[float]:
        self._prune()
        if not self._samples:
            return None
        return sum(latency for _, latency in self._samples) / len(self._samples)

    def percentile(self, p: float) -> Optional[float]:
        """Calcula o percentil `p` (0-100) exato das latencias
        atualmente na janela, usando interpolacao linear entre as
        amostras ordenadas mais proximas -- o metodo padrao de calculo
        de percentil (o mesmo usado por `numpy.percentile` com
        interpolacao linear)."""
        if not 0 <= p <= 100:
            raise ValueError("p deve estar entre 0 e 100")

        self._prune()
        if not self._samples:
            return None

        sorted_latencies = sorted(latency for _, latency in self._samples)
        if len(sorted_latencies) == 1:
            return sorted_latencies[0]

        rank = (p / 100.0) * (len(sorted_latencies) - 1)
        lower_index = math.floor(rank)
        upper_index = math.ceil(rank)

        if lower_index == upper_index:
            return sorted_latencies[lower_index]

        fraction = rank - lower_index
        return sorted_latencies[lower_index] + fraction * (sorted_latencies[upper_index] - sorted_latencies[lower_index])
