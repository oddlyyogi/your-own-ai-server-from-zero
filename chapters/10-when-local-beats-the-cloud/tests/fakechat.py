from types import SimpleNamespace


def call(name, **arguments):
    function = SimpleNamespace(name=name, arguments=arguments)
    return SimpleNamespace(function=function)


def reply(content="", *calls):
    return SimpleNamespace(content=content, tool_calls=list(calls) or None)


class ScriptedChat:
    """Stands in for ollama.Client.chat: plays back a list of replies."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.calls = []

    def chat(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(message=self.replies.pop(0))
