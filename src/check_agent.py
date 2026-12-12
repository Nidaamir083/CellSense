from src.agent import investigate

text, used = investigate("Investigate the health of battery B0005 and tell me what an engineer should look at.")
print("TOOLS USED:", used)
print()
print(text)