-- Extract the supplement links with the TeX Live tools used by the paper.
kpse.set_program_name("luatex")
require("lualibs")
require("newpax").writepax("awe_depth_supplement")
