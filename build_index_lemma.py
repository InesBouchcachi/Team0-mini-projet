import simplemma

words = ["entreprises", "développent", "applications", "travaillent"]

for word in words:
    print(word, "->", simplemma.lemmatize(word, lang="fr"))