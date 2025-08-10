I use gitea installed locally at http://192.168.178.79:3500
l'utente è balbettoni e la password è thegame23, inseriscile tu per completare il push.

Create a commit with this comment: $ARGUMENTS


Follow these steps:

1. Always start by running `git status` to check what a branch you're on.
2. Create or access the branch indicated in the first $ARGUMENTS, quindi `git checkout -b $ARGUMENTS`
3. Posizionati nel branch appena creato
4. Salva gli aggiornamenti `git add .`
5. Acquisisci il secondo $ARGUMENTS
6. Passa il secondo $ARGUMENTS come commit `sudo git commit -m "$ARGUMENTS"`
7. Fai push con come del primo $ARGUMENTS `sudo git push -u origin $ARGUMENTS` 