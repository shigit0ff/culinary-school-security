from flask import Blueprint, render_template, redirect, url_for, flash, abort
from flask_login import login_required, current_user

from models import db, Recipe
from forms import RecipeForm
from security import role_required, log_action

recipes_bp = Blueprint("recipes", __name__, url_prefix="/recipes")


@recipes_bp.route("/")
def catalog():
    recipes = Recipe.query.filter_by(is_published=True).order_by(Recipe.created_at.desc()).all()
    return render_template("recipes/catalog.html", recipes=recipes)


@recipes_bp.route("/<int:recipe_id>")
def detail(recipe_id):
    recipe = Recipe.query.get_or_404(recipe_id)
    if not recipe.is_published and (not current_user.is_authenticated or not current_user.has_role("employee", "admin")):
        abort(404)
    return render_template("recipes/detail.html", recipe=recipe)


@recipes_bp.route("/create", methods=["GET", "POST"])
@login_required
@role_required("employee", "admin")
def create():
    form = RecipeForm()
    if form.validate_on_submit():
        recipe = Recipe(
            title=form.title.data.strip(),
            description=form.description.data,
            ingredients=form.ingredients.data,
            cook_time_min=form.cook_time_min.data,
            author_id=current_user.id,
        )
        db.session.add(recipe)
        db.session.commit()
        log_action("create_recipe", "recipe", recipe.id)
        flash("Рецепт создан", "success")
        return redirect(url_for("recipes.detail", recipe_id=recipe.id))
    return render_template("recipes/form.html", form=form, title="Новый рецепт")


@recipes_bp.route("/<int:recipe_id>/edit", methods=["GET", "POST"])
@login_required
@role_required("employee", "admin")
def edit(recipe_id):
    recipe = Recipe.query.get_or_404(recipe_id)
    form = RecipeForm(obj=recipe)
    if form.validate_on_submit():
        recipe.title = form.title.data.strip()
        recipe.description = form.description.data
        recipe.ingredients = form.ingredients.data
        recipe.cook_time_min = form.cook_time_min.data
        db.session.commit()
        log_action("edit_recipe", "recipe", recipe.id)
        flash("Рецепт обновлён", "success")
        return redirect(url_for("recipes.detail", recipe_id=recipe.id))
    return render_template("recipes/form.html", form=form, title="Редактирование рецепта")
