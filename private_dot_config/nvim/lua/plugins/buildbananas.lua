return {
  dir = "~/projects/buildbananas/nvim",
  name = "buildbananas.nvim",
  keys = {
    { "<leader>bb", function() require("buildbananas").board() end, desc = "buildbananas board" },
    { "<leader>bd", function() require("buildbananas").design() end, desc = "buildbananas design" },
    { "<leader>bl", function() require("buildbananas").log() end, desc = "buildbananas log" },
    { "<leader>bg", function() require("buildbananas").diff() end, desc = "buildbananas diff" },
  },
}
