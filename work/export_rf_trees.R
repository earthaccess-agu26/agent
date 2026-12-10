# Usage: Rscript export_rf_trees.R MODEL.RData OUTPUT.csv
# The CSV contains the fitted model. Store it outside Git.
args <- commandArgs(trailingOnly = TRUE)
if (length(args) != 2L) stop("Expected a model path and an output CSV path.")

models <- new.env(parent = emptyenv())
load(args[[1L]], envir = models)
model <- models$rf2
forest <- model$forest
if (!inherits(model, "randomForest") || !identical(model$type, "classification") ||
    is.null(forest) || any(forest$ncat != 1L) ||
    !isTRUE(all.equal(forest$cutoff, rep(1 / length(model$classes), length(model$classes))))) {
  stop("Expected the fitted rf2 classification forest with numeric predictors and uniform cutoffs.")
}

format_tree <- function(tree) {
  lines <- character(forest$ndbigtree[tree])
  line_number <- 1L
  # Sample counts and deviance are placeholders. The saved forest stores the
  # branch rules and leaf predictions but does not store those node statistics.
  lines[1L] <- "1) root 1 0 0 (0)"

  visit <- function(node, id, depth) {
    if (forest$nodestatus[node, tree] == -1L) return(invisible(NULL))

    predictor <- names(forest$ncat)[forest$bestvar[node, tree]]
    threshold <- format(forest$xbestsplit[node, tree], digits = 17L,
                        scientific = FALSE, trim = TRUE, decimal.mark = ".")
    for (branch in 1:2) {
      child <- forest$treemap[node, branch, tree]
      child_id <- 2 * id + branch - 1
      leaf <- forest$nodestatus[child, tree] == -1L
      prediction <- if (leaf) forest$nodepred[child, tree] - 1L else 0L
      line_number <<- line_number + 1L
      lines[line_number] <<- sprintf("%s%.0f) %s %s %s 1 0 %d%s",
        strrep("  ", depth), child_id, predictor, c("<=", ">")[branch],
        threshold, prediction, if (leaf) " *" else "")
      visit(child, child_id, depth + 1L)
    }
  }

  visit(1L, 1, 1L)
  stopifnot(line_number == length(lines), all(nzchar(lines)))
  paste(lines, collapse = "#")
}

tree_strings <- vapply(seq_len(model$ntree), format_tree, character(1L))
write.csv(data.frame(tree_id = seq_along(tree_strings), tree = tree_strings),
          args[[2L]], row.names = FALSE)
print(data.frame(class_id = seq_along(model$classes) - 1L, label = model$classes))
cat("Exported", length(tree_strings), "fitted trees.\n")
