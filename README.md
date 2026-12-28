# Paraíba do Sul agora

Mapa da vazão calculada a cada hora em trechos de rio sem posto de medição, na bacia do Paraíba do Sul.

O app só abre com senha. O mapa fica cifrado no arquivo `mapa.bin`, na versão `dados` deste repositório, e é trocado a
cada hora pelo computador que faz a conta (AES-256-GCM, com a chave tirada da senha por scrypt). Aqui ficam só o
programa da página e o arquivo cifrado.

É vazão calculada. Não é medição, previsão nem alerta de cheia.
