from agent.actions import EFFECTS, clean, execute
from brain.state import BrainState


class ActingModule:
    name = "actions"

    def run(self, state: BrainState) -> bool:
        choice = state.decision
        if choice is None:
            return False

        arguments = choice.model_dump(exclude={"reason", "action"}, exclude_none=True)
        if choice.action == "reply_to_message":
            arguments["user"] = state.conversation_with
            arguments["text"] = state.reply_text
        if choice.action == "read_article" and state.article and state.reading:
            arguments["article_id"] = state.article["id"]
            arguments["title"] = clean(state.article["title"])
            arguments["source"] = state.article["source"]
            arguments["url"] = state.article["url"]
            arguments["summary"] = state.reading["summary"]
            arguments["rating"] = state.reading["rating"]
        result = execute(choice.action, arguments)
        if result is None:
            return False

        state.stats.apply(EFFECTS[choice.action])
        if result.get("observation"):
            state.remember({"role": "user", "content": result["observation"]})
        state.result = result
        return True