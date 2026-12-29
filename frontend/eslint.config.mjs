import ts from "typescript-eslint";
import angular from "angular-eslint";
export default [
  ...ts.config(
    {
      files: ["**/*.ts"],
      extends: [...ts.configs.recommended, ...angular.configs.tsRecommended],
      processor: angular.processInlineTemplates,
    },
    {
      files: ["**/*.html"],
      extends: [
        ...angular.configs.templateRecommended,
        ...angular.configs.templateAccessibility,
      ],
    },
  ),
];
