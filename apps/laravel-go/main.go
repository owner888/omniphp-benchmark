package main

import (
	"app/routes"
	laravel "go.laravel.com"
	"go.laravel.com/db"
	"go.laravel.com/db/postgres"
)

func main() {
	laravel.Run(laravel.Options{
		Routes:  laravel.Routes{API: routes.API, Health: "/up"},
		Drivers: []db.Driver{postgres.Driver},
	})
}
