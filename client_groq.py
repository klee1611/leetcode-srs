import asyncio
import os
import json
from groq import Groq
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# Configure Groq API
client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

# Configure MCP Server
server_params = StdioServerParameters(
    command="uv",
    args=["run", "server.py"],
    env={**os.environ, "DB_FILE": os.environ.get("DB_FILE", "leetcode_srs.db")}
)

async def run():
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            
            # 1. Get MCP tool list
            tools = await session.list_tools()
            print(f"\n🔌 Connected to MCP Server, loaded tools: {[t.name for t in tools.tools]}")

            # 2. Convert MCP tools to Groq function format
            groq_tools = []
            for t in tools.tools:
                # Groq uses OpenAI-compatible function calling format
                groq_tools.append({
                    "type": "function",
                    "function": {
                        "name": t.name,
                        "description": t.description,
                        "parameters": t.inputSchema
                    }
                })

            # 3. Initialize conversation history
            messages = []
            
            print("🤖 Groq AI ready! (Enter 'q' to quit)")
            print("   Model: llama-3.3-70b-versatile")

            while True:
                user_input = input("\nUser: ")
                if user_input.lower() == 'q': 
                    break

                # Add user message to history
                messages.append({
                    "role": "user",
                    "content": user_input
                })

                # 4. Send message to Groq
                response = client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=messages,
                    tools=groq_tools,
                    tool_choice="auto",
                    max_tokens=4096
                )

                assistant_message = response.choices[0].message
                
                # 5. Check if Groq wants to call a tool
                if assistant_message.tool_calls:
                    # Add assistant message with tool calls to history
                    messages.append({
                        "role": "assistant",
                        "content": assistant_message.content or "",
                        "tool_calls": [
                            {
                                "id": tc.id,
                                "type": "function",
                                "function": {
                                    "name": tc.function.name,
                                    "arguments": tc.function.arguments
                                }
                            } for tc in assistant_message.tool_calls
                        ]
                    })
                    
                    # Execute each tool call
                    for tool_call in assistant_message.tool_calls:
                        function_name = tool_call.function.name
                        function_args = json.loads(tool_call.function.arguments)
                        
                        print(f"🛠️  Groq requesting to execute: {function_name}({function_args})")
                        
                        # Execute MCP tool
                        result = await session.call_tool(function_name, function_args)
                        
                        print(f"✅ Execution result: {result.content}")
                        
                        # Add tool result to history
                        messages.append({
                            "role": "tool",
                            "tool_call_id": tool_call.id,
                            "content": str(result.content)
                        })
                    
                    # Get Groq's final response based on tool results
                    final_response = client.chat.completions.create(
                        model="llama-3.3-70b-versatile",
                        messages=messages,
                        max_tokens=4096
                    )
                    
                    final_message = final_response.choices[0].message
                    messages.append({
                        "role": "assistant",
                        "content": final_message.content
                    })
                    
                    if final_message.content:
                        print(f"\n🤖 Groq: {final_message.content}")
                else:
                    # No tool call, just add assistant response to history
                    messages.append({
                        "role": "assistant",
                        "content": assistant_message.content
                    })
                    
                    if assistant_message.content:
                        print(f"\n🤖 Groq: {assistant_message.content}")

if __name__ == "__main__":
    asyncio.run(run())
