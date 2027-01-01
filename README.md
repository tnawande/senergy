# Senergy

Find a spot the whole table likes. Send one link to the group chat, everyone answers a few questions, and Senergy ranks Waterloo places by how well they work for all of you.

Each friend is a chair at a round table. Pick a place and the chairs move: people who'd like it stay tucked in, people who wouldn't get pushed back.

## How it works

1. Each person says how loud, crowded and active they like a night out, plus their budget and whether they're 19 or older.
2. Senergy predicts a 1 to 5 rating for every person and place.
3. A place's group score is 60% the unhappiest person's rating and 40% the average, so a majority can't drag someone somewhere they'd hate. Age and budget are hard limits.
4. The group votes and the host picks.

Predictions start as a hand-written formula. `ml/train.py` trains a ridge regression on real ratings and tests it on people it has never seen. The model only replaces the formula if there are at least 150 ratings from 20 people and it beats both the formula and each place's average rating.

## Built with

| Part | Tools |
|---|---|
| Front end | React, TypeScript, Vite |
| API | Python, FastAPI, PostgreSQL |
| Model | scikit-learn for training, plain Python for predictions |
| Running it | Docker, AWS Lambda, CloudFormation, GitHub Actions |

## Run it

```
docker compose up --build
```

Then open http://localhost:8080.

To work on it without rebuilding each time, run Postgres yourself, then:

```
pip install -r requirements-dev.txt
DATABASE_URL=postgresql://localhost/senergy uvicorn senergy.main:app --port 8080 --reload
cd web && npm install && npm run dev
```

## Test it

```
createdb senergy_test     # the tests wipe this database
TEST_DATABASE_URL=postgresql://localhost/senergy_test pytest
cd web && npm test
```

## More

- [Requirements](docs/requirements.md): the problem, who it's for and how we'll know it works
- [Putting it on AWS](docs/aws-setup.md)

Place names and addresses come partly from [OpenStreetMap](https://www.openstreetmap.org/copyright) (ODbL). Noise, crowd, activity, price and 19+ values in `data/places.csv` are our own estimates.
