import logging
from dotenv import load_dotenv
from livekit.agents import JobContext, JobProcess, Agent, AgentSession, AgentServer, cli, inference
from livekit.plugins import silero
from livekit.plugins import groq

load_dotenv()

logger = logging.getLogger("context-variable")
logger.setLevel(logging.INFO)

# create an agent the accepts the context
class ContextAgent(Agent):
    def __init__(self, context_vars = None) ->None:
        instructions = """
                        Your are helpful agent you answer the user questions.
                        the user name is {name}. The user's age is {age}.
                        The user lives in {city}
                        """
        
        if context_vars:
            instructions = instructions.format(**context_vars)

        super().__init__(instructions=instructions)
    async def on_enter(self):
        self.session.generate_reply()

#server initialized
server = AgentServer()

#Preload the VAD using the setup_fnc
def prewarm(proc:JobProcess):
    proc.userdata['vad']= silero.VAD.load()
server.setup_fnc = prewarm


#defining the rtc session entrypoint
@server.rtc_session()
async def entrypoint(ctx: JobContext):
    ctx.log_context_fields = {"room":ctx.room.name}

    context_variables = {
        "name": "Aizaz Khan",
        "age" : "25",
        "city" : "Islamabad"
    }


    session = AgentSession(
        stt = inference.STT(model="deepgram/nova-3-general"),
        # llm=inference.LLM(model="openai/gpt-4.1-mini"),
        llm=groq.LLM(model="llama-3.1-8b-instant", temperature = 0.4),
        tts=inference.TTS(model="cartesia/sonic-3", voice="9626c31c-bec5-4cca-baa8-f8ba9e84c8bc"),
        vad=ctx.proc.userdata["vad"],
        preemptive_generation=True,
    )

    await session.start(agent=ContextAgent(context_vars = context_variables), room=ctx.room)
    await ctx.connect()



if __name__ == "__main__":
    cli.run_app(server)









