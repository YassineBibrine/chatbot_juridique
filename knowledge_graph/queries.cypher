// Compter les principaux types de nœuds
MATCH (n)
RETURN labels(n) AS labels, count(*) AS nombre
ORDER BY nombre DESC;

// Afficher une loi avec ses articles
MATCH (law:TexteJuridique)-[:CONTIENT_ARTICLE]->(article:Article)
WHERE law.numero = '02.24'
RETURN law.titre_ar AS loi,
       article.numero AS article,
       article.texte_integral AS texte
ORDER BY article.numero;

// Articles qui renvoient vers d'autres articles
MATCH (source:Article)-[ref:RENVOIE_A]->(target:Article)
RETURN source.numero AS depuis,
       source.law_name AS loi_source,
       ref.motif AS renvoi,
       target.numero AS vers,
       ref.preuve AS preuve
LIMIT 50;

// Trouver les entités mentionnées dans un article
MATCH (article:Article)-[:MENTIONNE]->(entity)
WHERE article.numero = '53'
RETURN article.id_article AS article,
       labels(entity) AS type_entite,
       coalesce(entity.nom_ar, entity.mention) AS entite
LIMIT 100;

// Parcours GraphRAG : article, entités et articles liés
MATCH (article:Article)
WHERE article.numero = '53'
OPTIONAL MATCH (article)-[:MENTIONNE]->(entity)
OPTIONAL MATCH (article)-[ref:RENVOIE_A]->(linked:Article)
RETURN article.id_article AS article,
       collect(DISTINCT coalesce(entity.nom_ar, entity.mention)) AS entites,
       collect(DISTINCT {
         article: linked.numero,
         preuve: ref.preuve
       }) AS articles_lies;

// Rechercher un texte juridique par mots-clés
MATCH (law:TexteJuridique)
WHERE law.titre_ar CONTAINS 'الضمان الاجتماعي'
RETURN law.id_texte AS id,
       law.titre_ar AS titre,
       law.source_file AS source;
MATCH (n)
UNWIND labels(n) AS type
RETURN type, count(*) AS nombre
ORDER BY nombre DESC;

MATCH (loi:TexteJuridique)-[:CONTIENT_ARTICLE]->(article:Article)
RETURN loi, article
LIMIT 25;

MATCH chemin=(a:Article)-[:RENVOIE_A]->(b:Article)
RETURN chemin
LIMIT 25;
