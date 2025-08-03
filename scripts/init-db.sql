-- scripts/init-db.sql

-- Crée l'utilisateur 'mas_user'. Remplacez 'folongzidane' par un mot de passe solide.
-- L'instruction 'IF NOT EXISTS' n'est pas standard pour CREATE USER, nous le gérons avec un bloc DO.
DO
$do$
BEGIN
   IF NOT EXISTS (
      SELECT FROM pg_catalog.pg_roles
      WHERE  rolname = 'mas_user') THEN

      CREATE USER mas_user WITH PASSWORD folongzidane;
   END IF;
END
$do$;

-- Crée la base de données 'mas_db' et définit 'mas_user' comme propriétaire.
-- Note : L'instruction 'IF NOT EXISTS' n'est pas standard pour CREATE DATABASE,
-- nous nous connecterons donc en tant que postgres et exécuterons cette commande.
-- Il est généralement plus simple de créer la base de données séparément.
-- Pour un script, nous pouvons utiliser ce contournement :
SELECT 'CREATE DATABASE mas_db'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = 'mas_db');

-- Une fois la base créée, connectez-vous-y et exécutez les commandes suivantes.
-- Le script ici suppose que vous vous reconnecterez à 'mas_db' pour exécuter le reste.
-- Pour simplifier l'exécution en une seule fois :

-- Donner toutes les permissions à 'mas_user' sur la base de données 'mas_db'.
GRANT ALL PRIVILEGES ON DATABASE mas_db TO mas_user;