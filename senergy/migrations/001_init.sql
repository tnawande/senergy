CREATE TABLE places (
  id          text PRIMARY KEY,
  name        text NOT NULL,
  category    text NOT NULL,
  kind        text NOT NULL CHECK (kind IN ('food', 'activity', 'outside')),
  area        text NOT NULL,
  address     text NOT NULL DEFAULT '',
  noise       smallint NOT NULL CHECK (noise BETWEEN 0 AND 10),
  crowd       smallint NOT NULL CHECK (crowd BETWEEN 0 AND 10),
  active      smallint NOT NULL CHECK (active BETWEEN 0 AND 10),
  price       smallint NOT NULL CHECK (price BETWEEN 0 AND 3),
  adults_only boolean NOT NULL,
  is_open     boolean NOT NULL DEFAULT true
);

CREATE TABLE people (
  id         uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  token_hash text NOT NULL UNIQUE,
  name       text NOT NULL CHECK (char_length(name) BETWEEN 1 AND 24),
  noise      smallint NOT NULL CHECK (noise BETWEEN 0 AND 10),
  crowd      smallint NOT NULL CHECK (crowd BETWEEN 0 AND 10),
  active     smallint NOT NULL CHECK (active BETWEEN 0 AND 10),
  budget     smallint NOT NULL CHECK (budget BETWEEN 0 AND 3),
  over_19    boolean NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE plans (
  id           text PRIMARY KEY,
  title        text NOT NULL CHECK (char_length(title) BETWEEN 1 AND 60),
  kind         text NOT NULL DEFAULT 'any' CHECK (kind IN ('any', 'food', 'activity', 'outside')),
  host_id      uuid REFERENCES people (id) ON DELETE SET NULL,
  picked_place text REFERENCES places (id),
  created_at   timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE seats (
  plan_id   text NOT NULL REFERENCES plans (id) ON DELETE CASCADE,
  person_id uuid NOT NULL REFERENCES people (id) ON DELETE CASCADE,
  joined_at timestamptz NOT NULL DEFAULT clock_timestamp(),
  vote      text REFERENCES places (id),
  PRIMARY KEY (plan_id, person_id)
);
CREATE INDEX seats_person ON seats (person_id);

CREATE TABLE ratings (
  person_id uuid NOT NULL REFERENCES people (id) ON DELETE CASCADE,
  place_id  text NOT NULL REFERENCES places (id),
  stars     smallint NOT NULL CHECK (stars BETWEEN 1 AND 5),
  rated_at  timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (person_id, place_id)
);
