After dependencies are installed run:
`flask --app app.py db init`
`flask --app app.py db migrate -m "initial schema"`
`flask --app app.py db upgrade`
