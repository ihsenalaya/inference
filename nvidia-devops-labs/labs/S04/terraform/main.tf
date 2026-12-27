# Maquette de capacité pure. Aucun provider, module externe, backend distant ou ressource.
terraform {
  required_version = ">= 1.9, < 2.0"
}

variable "cartes" {
  type    = number
  default = 2
}

variable "retrait" {
  type    = number
  default = 1
}

variable "restant_rps" {
  description = "Débit utile agrégé mesuré sur le parc restant, hypothèse ici."
  type        = number
  default     = 6
}

variable "pointe_rps" {
  type    = number
  default = 5
}

output "etude_canari" {
  value = {
    cartes_restantes = var.cartes - var.retrait
    besoin_rps       = var.pointe_rps * 1.2
    hypothese_rps    = var.restant_rps
  }
  precondition {
    condition     = var.retrait == 1 && var.cartes == floor(var.cartes) && var.cartes > var.retrait
    error_message = "Exiger une seule carte témoin et au moins une autre carte disponible."
  }
  precondition {
    condition     = var.pointe_rps > 0 && var.restant_rps >= 1.2 * var.pointe_rps
    error_message = "La capacité restante doit couvrir la pointe et 20 % de marge."
  }
}
