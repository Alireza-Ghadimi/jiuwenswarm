"""Suspend private replicas during model-only stages and queue waits."""
from ..webarena_shopping_rsi.reset import Store, qmp


class LaneStore(Store):
    def pause(self):
        qmp(self.monitor, self.port, "stop")

    def resume(self):
        qmp(self.monitor, self.port, "cont")

    def restore(self):
        self.resume()
        return super().restore()
