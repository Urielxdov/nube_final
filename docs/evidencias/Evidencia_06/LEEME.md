# Automatización y configuración

El código, las definiciones de contenedor y sus lockfiles se entregan en el repositorio local. El [workflow](../../../.github/workflows/ci-cd.yml) comprueba dependencias, pruebas, build, seguridad y Terraform. Con `workflow_dispatch` y permiso del ambiente protegido puede migrar, desplegar ECS, subir el frontend e invalidar CloudFront. Guarda URL del run, SHA, estado de pruebas y resultado si GitHub se habilita. El caso PR-12 se ejecuta con el parámetro `verify_failure_gate`.

Para probar PR-12 en el repositorio autorizado, inicia un run manual sobre `main` con `verify_failure_gate=true` y `deploy=true`, con la variable de repositorio ya habilitada para despliegues. Comprueba que el job de pruebas falle y que GitHub marque el job de despliegue como omitido antes de solicitar aprobación de entorno. Devuelve el opt-in del repositorio al valor acordado tras el ensayo.

Validaciones locales del 29 de noviembre de 2026:

- Vite y TypeScript compilaron. Ruff, ESLint y Actionlint devolvieron código 0. Los dos scripts Bash pasaron `bash -n`.
- Terraform instaló el proveedor AWS 6.43.0 con checksums para Linux y Windows. `fmt`, `validate` y tres pruebas de perfiles simulados pasaron.
- `pip-audit` consultó las listas fijadas de API y Lambda y no reportó vulnerabilidades conocidas. `npm audit` devolvió cero vulnerabilidades.
- Trivy 0.69.3 reportó 0 hallazgos HIGH/CRITICAL con corrección disponible en cada una de las imágenes locales API y web después de actualizar las capas base.
- El ZIP de Lambda se produjo con ruedas Linux x86_64 y Python 3.12. La invocación administrada se verifica en AWS.
