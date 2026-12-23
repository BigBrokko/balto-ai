from agent.actions import EFFECTS, clean, execute
from brain.modules.body import POSES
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
            arguments["reaction"] = state.reading.get("reaction", "")
            arguments["requested_by"] = state.article.get("requested_by", "")
        result = execute(choice.action, arguments)
        if result is None:
            return False

        state.stats.apply(EFFECTS[choice.action])
        if choice.action in POSES:
            state.pose, state.pose_ticks = POSES[choice.action]
        reply = result.get("reply")
        say = f"@{reply['to']} {reply['message']}" if reply else result.get("say")
        if say:
            state.speech_queue = say
        if result.get("observation"):
            state.remember({"role": "user", "content": result["observation"]})
        if result.get("article"):
            state.last_article = result["article"]
        if choice.action == "reply_to_message" and state.request and state.request["agree"]:
            state.intention = {key: state.request[key] for key in ("action", "article", "by")}
        state.result = result
        return True