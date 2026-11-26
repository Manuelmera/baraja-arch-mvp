from .contracts import GameMode, IGameModePlugin


class GameModeRegistry:
    def __init__(self) -> None:
        self._plugins: dict[GameMode, IGameModePlugin] = {}

    def register(self, plugin: IGameModePlugin) -> None:
        self._plugins[plugin.get_mode()] = plugin

    def get_plugin(self, mode: GameMode) -> IGameModePlugin:
        if mode not in self._plugins:
            raise ValueError(f"Modalidad no registrada: {mode}")
        return self._plugins[mode]
