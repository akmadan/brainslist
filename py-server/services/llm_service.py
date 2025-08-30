# from langchain_core.messages import HumanMessage, AIMessage
# from langchain.chat_models import init_chat_model


# class LLMService:
#     def __init__(self):
#         self.model = init_chat_model("gemini-2.5-flash", model_provider="google_genai")

#     async def generate_response(self, human_message: str):
#         try:
#             # get the previous messages

#             # create a message history list with latest message
#             messages_history.append(HumanMessage(content=human_message))

#             # generate a new response
#             response = self.model.invoke(messages_history)
#             print(response)

#             # add this response as assistant message to message history
#             messages_history.append(AIMessage(content=response.content))

#             # return the latest response content as string
#             return response.content

#         except Exception as e:
#             print(e)
#             return str(e)
