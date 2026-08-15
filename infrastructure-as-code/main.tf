variable "files" {
  type        = map(number)
  description = "Map of file identifiers to their numeric index values (excluding the 2nd resource, index 1)."
  default = {
    "0" = 0
    "2" = 2
    "3" = 3
    "4" = 4
  }
}

resource "local_file" "foo" {
  for_each = var.files
  content  = "# Some content for file ${each.value}"
  filename = "file${each.value}.txt"
}