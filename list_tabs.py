with open('frontend/dist/assets/index-Cv6k5Sef.js', 'r', encoding='utf-8') as f:
    text = f.read()

# Let's find where tabs are defined: e.g. navbar or tab list
idx = text.find('chartMode')
print("Snippet around chartMode:")
print(text[max(0, idx - 400):min(len(text), idx + 800)])
