import json

# Read the notebook
with open('executed_fixed3.ipynb', 'r', encoding='utf-8') as f:
    notebook = json.load(f)

# Find and fix the cell with ChatGPTAgent
for cell in notebook['cells']:
    if cell['cell_type'] == 'code' and 'source' in cell:
        new_source = []
        for line in cell['source']:
            # Replace ChatGPTAgent with KananaAgent
            if 'ChatGPTAgent(agent_name="Player BLUE", model="gpt-4o")' in line:
                line = line.replace('ChatGPTAgent(agent_name="Player BLUE", model="gpt-4o")', 'KananaAgent(agent_name="Player BLUE")')
                print(f"Fixed BLUE agent line")
            if 'ChatGPTAgent(agent_name="Player RED", model="gpt-4o")' in line:
                line = line.replace('ChatGPTAgent(agent_name="Player RED", model="gpt-4o")', 'KananaAgent(agent_name="Player RED")')
                print(f"Fixed RED agent line")
            new_source.append(line)
        cell['source'] = new_source

# Write back
with open('executed_fixed3.ipynb', 'w', encoding='utf-8') as f:
    json.dump(notebook, f, indent=1, ensure_ascii=False)

print("Notebook fixed successfully!")
