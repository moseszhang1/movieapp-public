[![Review Assignment Due Date](https://classroom.github.com/assets/deadline-readme-button-22041afd0340ce965d47ae6ef1cefeee28c7c493a6346c4f15d667ab976d596c.svg)](https://classroom.github.com/a/hLqvXyMi)

# To Run Locally
1. Set `data-login_uri` to proper local deployment URI in `moviesite/templates/moviesite/login_librarian.html` and `moviesite/templates/moviesite/login_patron.html`

2. Set `DEBUG=True` in `movierentals/settings.py`

3. Create `movierentals/.env` (secrets found in our shared doc)
```
GOOGLE_OAUTH_CLIENT_ID=""
GOOGLE_OAUTH_CLIENT_SECRET="a"
SECRET_KEY=""
DATABASE_URL=""
AWS_ACCESS_KEY_ID=""
AWS_SECRET_ACCESS_KEY=""
AWS_STORAGE_BUCKET_NAME=""
AWS_S3_REGION_NAME=""
```

4. Apply migrations locally (if `models.py` changed)
```
python manage.py migrate
```

5. To create a superuser (if a librarian doesn't exist yet)
```
python manage.py createsuperuser
```

6. Run app locally
```
python manage.py runserver
```

7. Access locally at http://127.0.0.1:8000/

# To Run Remotely
1. Set `data-login_uri` to proper production deployment URI in `moviesite/templates/moviesite/login_librarian.html` and `moviesite/templates/moviesite/login_patron.html`

2. Set `DEBUG=False` in `movierentals/settings.py`

3. Apply migrations (if `models.py` changed) remotely in Heroku CLI (download if needed) 
```
heroku run python manage.py migrate --app movierentals
```
NOTE: Do not delete migrations. Migrations build on top of each other. You can delete all migrations and start from scratch IF you clear/nuke the database.

4. Deploy development server in Heroku (either by pushing to main which automatically deploys it or manually deploying it on heroku.com)

5. Access remotely at https://movierentals-23360a91dbb1.herokuapp.com/