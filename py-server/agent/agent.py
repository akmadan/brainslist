import json
import logging
from typing import Dict, Any, List, Optional
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain.chat_models import init_chat_model
from .prompts import Prompts
from .tools import Tools

logger = logging.getLogger(__name__)


class Agent:
    def __init__(self):
        """Initialize the Agent with LLM model, prompts, and tools."""
        try:
            # Initialize components
            self.model = init_chat_model("gemini-2.5-flash", model_provider="google_genai")
            self.prompts = Prompts()
            self.tools = Tools()
            
            # Get system prompt
            self.system_prompt = self.prompts.get_agent_system_prompt()
            
            # Initialize conversation history
            self.conversation_history = []
            
            logger.info("Agent initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Agent: {str(e)}")
            raise Exception("Agent initialization failed")
    
    async def run(self, user_message: str) -> str:
        """
        Main method to process user message using ReAct framework.
        
        Args:
            user_message (str): The user's input message
            
        Returns:
            str: The agent's final response
        """
        try:
            logger.info(f"Processing user message: {user_message}")
            
            # Initialize ReAct loop
            max_iterations = 5
            iteration = 0
            
            # Add user message to conversation
            self.conversation_history.append(HumanMessage(content=user_message))
            
            while iteration < max_iterations:
                iteration += 1
                logger.info(f"ReAct iteration {iteration}")
                
                # Step 1: REASON - Analyze the situation and decide what to do
                reasoning = await self._reason(user_message, iteration)
                logger.info(f"Reasoning: {reasoning}")
                
                # Step 2: ACT - Execute the decided action
                action_result = await self._act(reasoning, user_message)
                logger.info(f"Action result: {action_result}")
                
                # Step 3: OBSERVE - Check if goal is achieved
                if self._is_goal_achieved(action_result, reasoning):
                    logger.info("Goal achieved, generating final response")
                    final_response = await self._generate_final_response(user_message, action_result)
                    self.conversation_history.append(AIMessage(content=final_response))
                    return final_response
                
                # If not achieved, continue the loop
                user_message = f"Previous action result: {action_result}. Continue to achieve the goal."
            
            # If max iterations reached, return current best response
            logger.warning("Max iterations reached, returning current response")
            return await self._generate_final_response(user_message, "Maximum iterations reached")
            
        except Exception as e:
            logger.error(f"Error in agent run: {str(e)}")
            return f"I encountered an error while processing your request: {str(e)}"
    
    async def _reason(self, user_message: str, iteration: int) -> str:
        """
        Reasoning step: Analyze the situation and decide what action to take.
        
        Args:
            user_message (str): The user's message
            iteration (int): Current iteration number
            
        Returns:
            str: Reasoning and decision
        """
        try:
            reasoning_prompt = f"""
            You are in iteration {iteration} of the ReAct loop.
            
            USER MESSAGE: {user_message}
            
            CONVERSATION HISTORY:
            {self._format_conversation_history()}
            
            Based on the system prompt and available tools, analyze the user's intent and decide what action to take:
            
            1. INTENT ANALYSIS: Is the user trying to save new information or retrieve existing information?
            2. TOOL SELECTION: Which tool should be used? (save_new_resource_in_vector_db or get_matching_resources_from_vector_db)
            3. PARAMETER EXTRACTION: What parameters should be passed to the selected tool?
            4. NEXT ACTION: What specific action should be taken?
            
            IMPORTANT: Respond with ONLY valid JSON, no markdown formatting, no code blocks, no additional text.
            
            JSON Response Format:
            {{
                "intent": "save|search|none",
                "tool": "tool_name|none",
                "parameters": {{
                    "param1": "value1",
                    "param2": "value2"
                }},
                "reasoning": "Explanation of your decision",
                "action": "Specific action to take"
            }}
            
            For greetings or unclear intent, use:
            {{
                "intent": "none",
                "tool": "none",
                "parameters": {{}},
                "reasoning": "User sent a greeting or unclear message",
                "action": "Provide helpful response asking what they want to do"
            }}
            """
            
            # Get reasoning from LLM
            messages = [
                SystemMessage(content=self.system_prompt),
                HumanMessage(content=reasoning_prompt)
            ]
            
            response = self.model.invoke(messages)
            reasoning = response.content
            
            logger.info(f"Reasoning response: {reasoning}")
            return reasoning
            
        except Exception as e:
            logger.error(f"Error in reasoning: {str(e)}")
            return json.dumps({
                "intent": "unknown",
                "tool": "none",
                "parameters": {},
                "reasoning": f"Error in reasoning: {str(e)}",
                "action": "return_error"
            })
    
    async def _act(self, reasoning: str, user_message: str) -> str:
        """
        Action step: Execute the decided action using appropriate tools.
        
        Args:
            reasoning (str): The reasoning and decision from previous step
            user_message (str): Original user message
            
        Returns:
            str: Result of the action
        """
        try:
            # Parse reasoning JSON - handle markdown code blocks
            try:
                # Extract JSON from markdown code blocks if present
                if reasoning.strip().startswith("```json"):
                    # Remove markdown formatting
                    json_content = reasoning.strip()
                    json_content = json_content.replace("```json", "").replace("```", "").strip()
                    reasoning_data = json.loads(json_content)
                else:
                    reasoning_data = json.loads(reasoning)
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse reasoning JSON: {str(e)}")
                logger.error(f"Raw reasoning: {reasoning}")
                return "Error: Could not parse reasoning"
            
            intent = reasoning_data.get("intent", "unknown")
            tool_name = reasoning_data.get("tool", "none")
            parameters = reasoning_data.get("parameters", {})
            
            logger.info(f"Executing action: {tool_name} with parameters: {parameters}")
            
            # Execute appropriate tool
            if tool_name == "save_new_resource_in_vector_db":
                data = parameters.get("data", user_message)
                metadata = parameters.get("metadata", {})
                
                success = await self.tools.save_new_resource_in_vector_db(data, metadata)
                
                if success:
                    return f"Successfully saved resource: '{data}' with metadata: {metadata}"
                else:
                    return f"Failed to save resource: '{data}'"
            
            elif tool_name == "get_matching_resources_from_vector_db":
                query = parameters.get("query", user_message)
                filter_by_metadata = parameters.get("filter_by_metadata", None)
                limit = parameters.get("limit", 10)
                
                results = await self.tools.get_matching_resources_from_vector_db(
                    query, filter_by_metadata, limit
                )
                
                if results:
                    formatted_results = self._format_search_results(results)
                    return f"Found {len(results)} matching resources:\n{formatted_results}"
                else:
                    return f"No matching resources found for query: '{query}'"
            
            elif tool_name == "none" or intent == "none":
                return "No tool action needed. User sent a greeting or unclear message."
            
            else:
                return f"No action taken. Unknown tool: {tool_name}"
                
        except Exception as e:
            logger.error(f"Error in action execution: {str(e)}")
            return f"Error executing action: {str(e)}"
    
    def _is_goal_achieved(self, action_result: str, reasoning: str) -> bool:
        """
        Check if the goal has been achieved based on action result.
        
        Args:
            action_result (str): Result of the last action
            reasoning (str): The reasoning from previous step
            
        Returns:
            bool: True if goal is achieved, False otherwise
        """
        try:
            # Parse reasoning to understand intent - handle markdown code blocks
            try:
                if reasoning.strip().startswith("```json"):
                    json_content = reasoning.strip()
                    json_content = json_content.replace("```json", "").replace("```", "").strip()
                    reasoning_data = json.loads(json_content)
                else:
                    reasoning_data = json.loads(reasoning)
            except json.JSONDecodeError:
                logger.error("Failed to parse reasoning JSON in goal check")
                return False
            
            intent = reasoning_data.get("intent", "unknown")
            
            # Check if action was successful
            if "Error" in action_result or "Failed" in action_result:
                return False
            
            # For save operations, success means goal achieved
            if intent == "save" and "Successfully saved" in action_result:
                return True
            
            # For search operations, having results means goal achieved
            if intent == "search" and ("Found" in action_result or "matching resources" in action_result):
                return True
            
            # If we have a meaningful result, consider goal achieved
            if len(action_result.strip()) > 10 and not action_result.startswith("No action"):
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error checking goal achievement: {str(e)}")
            return False
    
    async def _generate_final_response(self, user_message: str, action_result: str) -> str:
        """
        Generate the final response to the user.
        
        Args:
            user_message (str): Original user message
            action_result (str): Result of the final action
            
        Returns:
            str: Final response to user
        """
        try:
            final_prompt = f"""
            USER MESSAGE: {user_message}
            ACTION RESULT: {action_result}
            
            Based on the action result, provide a helpful and natural response to the user.
            Make sure to:
            1. Address the user's original request
            2. Present results in a clear and organized way
            3. Be helpful and suggest next steps if appropriate
            4. Keep the response conversational and friendly
            
            Response:
            """
            
            messages = [
                SystemMessage(content=self.system_prompt),
                HumanMessage(content=final_prompt)
            ]
            
            response = self.model.invoke(messages)
            return response.content
            
        except Exception as e:
            logger.error(f"Error generating final response: {str(e)}")
            return f"I've processed your request. Here's what happened: {action_result}"
    
    def _format_conversation_history(self) -> str:
        """Format conversation history for context."""
        if not self.conversation_history:
            return "No previous conversation."
        
        formatted = []
        for i, message in enumerate(self.conversation_history[-5:]):  # Last 5 messages
            role = "User" if isinstance(message, HumanMessage) else "Assistant"
            formatted.append(f"{role}: {message.content}")
        
        return "\n".join(formatted)
    
    def _format_search_results(self, results: List[Dict[str, Any]]) -> str:
        """Format search results for display."""
        formatted = []
        for i, result in enumerate(results, 1):
            score = result.get("score", 0)
            content = result.get("content", "No content")
            metadata = result.get("metadata", {})
            
            formatted.append(f"{i}. Score: {score:.3f}")
            formatted.append(f"   Content: {content[:200]}...")
            if metadata:
                formatted.append(f"   Metadata: {metadata}")
            formatted.append("")
        
        return "\n".join(formatted)
    
    def reset_conversation(self):
        """Reset the conversation history."""
        self.conversation_history = []
        logger.info("Conversation history reset")
    
    