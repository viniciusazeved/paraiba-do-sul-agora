# Paraíba do Sul agora

Mapa da vazão calculada a cada hora no rio Paraíba do Sul e em 933 trechos dos seus afluentes, com a série de cada um desde outubro de 2022.

O app só abre com senha. O mapa fica cifrado no arquivo `mapa.bin`, na versão `dados` deste repositório, e é trocado a
cada hora pelo computador que faz a conta (AES-256-GCM, com a chave tirada da senha por scrypt). As séries ficam no
ramo `serie`, cifradas também, uma por trecho. Aqui ficam só o programa da página e os arquivos cifrados.

É vazão calculada. Não é medição, previsão nem alerta de cheia.
