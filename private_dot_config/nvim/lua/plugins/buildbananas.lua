return {
  dir = "~/projects/buildbananas/nvim",
  name = "buildbananas.nvim",
  keys = {
    { "<leader>B", function() require("buildbananas").board() end, desc = "buildbananas board" },
  },
}
