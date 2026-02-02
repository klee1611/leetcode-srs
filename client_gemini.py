import asyncio
import os
import google.generativeai as genai
from google.generativeai.types import content_types
from collections.abc import Iterable
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# Configure your API KEY
genai.configure(api_key=os.environ.get("GEMINI_API_KEY"))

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

            # 2. Convert MCP tools to Gemini Function Declarations
            def clean_schema(schema, parent_key=None):
                """Convert JSON Schema to Gemini format, remove incompatible fields"""
                if not isinstance(schema, dict):
                    return schema
                
                cleaned = {}
                for key, value in schema.items():
                    # 'title' as metadata should be removed, but keep it as a properties key
                    if key in ['additionalProperties', '$schema', 'default']:
                        continue
                    elif key == 'title' and parent_key != 'properties':
                        # Only remove schema metadata title, not title keys in properties
                        continue
                    elif key == 'type' and isinstance(value, str):
                        # Convert type to uppercase (string -> STRING)
                        cleaned[key] = value.upper()
                    elif isinstance(value, dict):
                        # Recursively clean child objects, pass current key as parent_key
                        cleaned[key] = clean_schema(value, parent_key=key)
                    elif isinstance(value, list) and key != 'required':
                        cleaned[key] = [clean_schema(item, parent_key=key) if isinstance(item, dict) else item for item in value]
                    else:
                        cleaned[key] = value
                
                # Handle required, ensure all fields are defined in properties
                if 'required' in schema and 'properties' in cleaned:
                    cleaned['required'] = [field for field in schema['required'] if field in cleaned['properties']]
                
                return cleaned
            
            gemini_tools = []
            for t in tools.tools:
                cleaned_params = clean_schema(t.inputSchema)
                gemini_tools.append({
                    'name': t.name,
                    'description': t.description,
                    'parameters': cleaned_params
                })

            # 3. Initialize Gemini model
            model = genai.GenerativeModel(
                model_name='models/gemini-1.5-flash',
                tools=gemini_tools
            )

            # Start Chat Session (enable_automatic_function_calling could let SDK handle some logic,
            # but for MCP integration, we handle it manually for stability)
            chat = model.start_chat(enable_automatic_function_calling=False)

            print("🤖 Gemini ready! (Enter 'q' to quit)")

            while True:
                user_input = input("\nUser: ")
                if user_input.lower() == 'q': break

                # 4. Send message to Gemini
                response = chat.send_message(user_input)
                
                # 5. Check if Gemini wants to call a tool (Function Call)
                # Gemini's response structure has parts, check if there's a function_call
                for part in response.parts:
                    if fn := part.function_call:
                        print(f"🛠️  Gemini requesting to execute: {fn.name}({fn.args})")
                        
                        # Execute MCP tool
                        # Note: fn.args is a ProtoMap, convert to dict
                        args_dict = dict(fn.args)
                        result = await session.call_tool(fn.name, args_dict)
                        
                        print(f"✅ Execution result: {result.content}")

                        # 6. Send result back to Gemini
                        # Gemini needs you to send back a function_response
                        response_part = genai.protos.Part(
                            function_response=genai.protos.FunctionResponse(
                                name=fn.name,
                                response={'result': str(result.content)}
                            )
                        )
                        
                        # Let Gemini respond based on the tool result
                        final_response = chat.send_message([response_part])
                        if hasattr(final_response, 'text') and final_response.text:
                            print(f"\n🤖 Gemini: {final_response.text}")
                        break # Assume only one tool call at a time
                else:
                    # If no tool was called, print the response directly
                    try:
                        if hasattr(response, 'text') and response.text:
                            print(f"\n🤖 Gemini: {response.text}")
                    except ValueError:
                        # Handle case where response has no valid text
                        print(f"\n🤖 Gemini: [No text response]")

if __name__ == "__main__":
    asyncio.run(run())
