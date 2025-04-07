[![Review Assignment Due Date](https://classroom.github.com/assets/deadline-readme-button-22041afd0340ce965d47ae6ef1cefeee28c7c493a6346c4f15d667ab976d596c.svg)](https://classroom.github.com/a/hLqvXyMi)

# To Build
1. Create `movierentals/.env`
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

2. Apply migrations
```
python manage.py migrate
```

3. To create a superuser
```
python manage.py createsuperuser
```

# To Run Locally
1. Set `data-login_uri` to proper testing URI in `moviesite/templates/moviesite/login_librarian.html`

2. Set `DEBUG=True` in `movierentals/settings.py`

3. Run development server
```
python manage.py runserver
```

4. Access locally at http://127.0.0.1:8000/ or remotely at https://movierentals-23360a91dbb1.herokuapp.com/
